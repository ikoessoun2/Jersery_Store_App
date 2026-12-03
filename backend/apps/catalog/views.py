"""Expose catalog resources through consistent DRF actions and permissions."""

from django.db import transaction
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import mixins, viewsets
from rest_framework.filters import SearchFilter
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import SAFE_METHODS, AllowAny
from rest_framework.response import Response

from apps.users.permissions import IsAdministrator
from backend.pagination import OptionalCatalogPagination

from .exceptions import ResourceNotFoundException
from .repository import CatalogRepository
from .serializer import (
    CategorySerializer,
    ProductImageSerializer,
    ProductSerializer,
    ProductVariantSerializer,
    SizeSerializer,
)
from .service import (
    CategoryService,
    ProductImageService,
    ProductService,
    ProductVariantService,
    SizeService,
)


INVALID = OpenApiResponse(description="The submitted fields or resource references are invalid.")
NOT_FOUND = OpenApiResponse(description="The resource does not exist in the active catalog.")
CONFLICT = OpenApiResponse(description="A duplicate value or protected relationship blocks the write.")
AUTH_REQUIRED = OpenApiResponse(description="A valid access cookie is required for catalog writes.")
FORBIDDEN = OpenApiResponse(description="Only administrators can modify the catalog.")
WRITE_ERRORS = {401: AUTH_REQUIRED, 403: FORBIDDEN, 409: CONFLICT}


class CatalogViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin,
    mixins.DestroyModelMixin, viewsets.GenericViewSet,
):
    """Serve public reads and administrator writes using a resource-specific service.

    The router keeps the existing numeric IDs and unpaginated catalog lists.
    DRF validates and serializes data while the services enforce write rules.
    """

    lookup_value_regex = r"\d+"
    permission_classes = [IsAdministrator]
    pagination_class = OptionalCatalogPagination
    filter_backends = [SearchFilter, DjangoFilterBackend]

    def get_permissions(self):
        """Permit public reads and require the administrator role for every write."""
        if self.request.method in SAFE_METHODS:
            return [AllowAny()]
        return super().get_permissions()

    def get_queryset(self):
        """Lock detail writes so validation and persistence operate on the same row."""
        queryset = super().get_queryset()
        if self.action in ("update", "partial_update", "destroy"):
            return queryset.select_for_update(of=("self",))
        return queryset

    @transaction.atomic
    def perform_create(self, serializer):
        """Save validated data and any related changes in one transaction."""
        serializer.instance = self.service.create(serializer.validated_data)

    def partial_update(self, request, *args, **kwargs):
        """Preserve omitted fields when writing a partial payload."""
        return self.update_record(request, partial=True)

    @transaction.atomic
    def update_record(self, request, *, partial):
        """Lock the target, validate its input, then serialize the updated record."""
        record = self.get_object()
        serializer = self.get_serializer(record, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.service.update(record, serializer.validated_data)
        return Response(serializer.data)

    @extend_schema(summary="Delete a catalog record", responses={
        204: None, 404: NOT_FOUND, **WRITE_ERRORS,
    })
    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        """Keep the target locked until its delete and relationship checks complete."""
        return super().destroy(request, *args, **kwargs)

    def perform_destroy(self, instance):
        """Apply the selected resource's soft or physical deletion policy."""
        self.service.delete(instance)


class ReplaceableCatalogViewSet(CatalogViewSet):
    """Add full replacement to resources whose router supports PUT."""

    def update(self, request, *args, **kwargs):
        """Validate a complete payload and persist it through the shared update path."""
        return self.update_record(request, partial=False)


def catalog_schema(serializer, tag, *, replace=False, product_rules=False):
    """Document inferred resource schemas together with actual status codes."""
    list_responses = {200: serializer(many=True), 401: AUTH_REQUIRED}
    create_responses = {201: serializer, 400: INVALID, **WRITE_ERRORS}
    if product_rules:
        list_responses[404] = NOT_FOUND
        create_responses[404] = OpenApiResponse(description="The category is unavailable.")
    update_responses = {200: serializer, 400: INVALID, 404: NOT_FOUND, **WRITE_ERRORS}
    actions = {
        "list": extend_schema(
            summary="Search and list public records",
            description="Include page or page_size for a page envelope. Without either, this returns an array.",
            responses=list_responses,
        ),
        "retrieve": extend_schema(summary="Retrieve a public record", responses={
            200: serializer, 401: AUTH_REQUIRED, 404: NOT_FOUND,
        }),
        "create": extend_schema(summary="Create a catalog record", responses=create_responses),
        "partial_update": extend_schema(
            summary="Update supplied catalog fields", responses=update_responses,
        ),
    }
    if replace:
        actions["update"] = extend_schema(
            summary="Replace catalog fields", responses=update_responses,
        )
    def decorate(view_class):
        """Add action schemas and the resource group to the concrete view."""
        return extend_schema(tags=[tag])(extend_schema_view(**actions)(view_class))

    return decorate


@catalog_schema(CategorySerializer, "Catalog: Categories", replace=True)
class CategoryViewSet(ReplaceableCatalogViewSet):
    """Manage public categories and protect products that refer to them."""

    queryset = CatalogRepository.categories
    serializer_class = CategorySerializer
    search_fields = ["name", "description"]
    service = CategoryService


@catalog_schema(ProductSerializer, "Catalog: Products", product_rules=True)
class ProductViewSet(CatalogViewSet):
    """Manage active products with PATCH and retain their soft-deleted rows."""

    queryset = CatalogRepository.products.prefetch_related("images")
    serializer_class = ProductSerializer
    filterset_fields = ["category"]
    search_fields = ["name", "description", "category__name"]
    service = ProductService

    def list(self, request, *args, **kwargs):
        """Preserve the product collection's 404 response when no products exist."""
        if not {"search", "page", "page_size", "category"}.intersection(request.query_params):
            if not self.get_queryset().exists():
                raise ResourceNotFoundException("No products found.")
        return super().list(request, *args, **kwargs)


@catalog_schema(SizeSerializer, "Catalog: Sizes", replace=True)
class SizeViewSet(ReplaceableCatalogViewSet):
    """Manage reusable size labels and protect variant references."""

    queryset = CatalogRepository.sizes
    serializer_class = SizeSerializer
    search_fields = ["name"]
    service = SizeService


@catalog_schema(ProductVariantSerializer, "Catalog: Variants", replace=True)
class ProductVariantViewSet(ReplaceableCatalogViewSet):
    """Manage variants and exclude variants whose products are soft-deleted."""

    queryset = CatalogRepository.variants
    serializer_class = ProductVariantSerializer
    filterset_fields = ["product", "size"]
    search_fields = ["sku", "product__name", "size__name"]
    service = ProductVariantService


@catalog_schema(ProductImageSerializer, "Catalog: Images", replace=True)
class ProductImageViewSet(ReplaceableCatalogViewSet):
    """Expose product images publicly and accept multipart uploads from administrators."""

    queryset = CatalogRepository.images
    serializer_class = ProductImageSerializer
    service = ProductImageService
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ["product"]

    def get_object(self):
        """Lock the parent before any written gallery row, matching image creation."""
        if self.action in ("update", "partial_update", "destroy"):
            image = get_object_or_404(CatalogRepository.images, pk=self.kwargs["pk"])
            get_object_or_404(CatalogRepository.products.select_for_update(of=("self",)), pk=image.product_id)
        return super().get_object()
