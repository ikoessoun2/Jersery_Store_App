"""Provide authenticated administrators with dashboard data and searchable lists."""

from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.filters import SearchFilter
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.inventory.repository import InventoryRepository
from apps.orders.models import Receipt
from apps.payments.models import Payment
from apps.users.permissions import IsAdministrator
from backend.pagination import AdministrativePagination

from .filters import StockFilter
from .serializer import (
    DashboardSerializer, StaffOrderSerializer, StaffPaymentSerializer, StaffReceiptSerializer,
    StaffStockSerializer,
)
from .service import dashboard_metrics, operational_orders


ACCESS_ERRORS = {
    401: OpenApiResponse(description="A valid access cookie is required."),
    403: OpenApiResponse(description="An administrator account is required."),
}


class DashboardView(APIView):
    """Expose summarized administrative KPIs from current system records."""

    permission_classes = [IsAdministrator]

    @extend_schema(
        tags=["Backoffice"], summary="Read dashboard metrics",
        responses={200: DashboardSerializer, **ACCESS_ERRORS},
    )
    def get(self, request):
        """Return all metrics and recent order summaries in one request."""
        return Response(DashboardSerializer(dashboard_metrics()).data)


class StaffListView(ListAPIView):
    """Apply the common administrator permission, pagination, and search contract."""

    permission_classes = [IsAdministrator]
    pagination_class = AdministrativePagination
    filter_backends = [SearchFilter, DjangoFilterBackend]


class StaffStockView(StaffListView):
    """List current on-hand, reserved, and available stock per variant."""

    serializer_class = StaffStockSerializer
    filterset_class = StockFilter
    search_fields = ["sku", "product__name", "size__name"]

    def get_queryset(self):
        """Keep active variants visible even before their first adjustment."""
        return InventoryRepository.with_availability().select_related("product", "size").order_by("pk")

    @extend_schema(tags=["Backoffice"], summary="Search and page stock positions",
                   responses={200: StaffStockSerializer(many=True), **ACCESS_ERRORS})
    def get(self, request, *args, **kwargs):
        """Return a page of administrator stock positions."""
        return super().get(request, *args, **kwargs)


class StaffOrdersView(StaffListView):
    """List checkout orders with their frozen item and receipt references."""

    serializer_class = StaffOrderSerializer
    filterset_fields = ["state"]
    search_fields = ["id", "customer__email", "state", "lines__sku"]

    def get_queryset(self):
        """Exclude editable carts from operational order history."""
        return operational_orders()

    @extend_schema(tags=["Backoffice"], summary="Search and page checkout orders",
                   responses={200: StaffOrderSerializer(many=True), **ACCESS_ERRORS})
    def get(self, request, *args, **kwargs):
        """Return a page of checkout orders and line snapshots."""
        return super().get(request, *args, **kwargs)


class StaffPaymentsView(StaffListView):
    """List simulated outcomes by payment ID, order reference, and outcome."""

    queryset = Payment.objects.order_by("-created_at", "pk")
    serializer_class = StaffPaymentSerializer
    filterset_fields = ["outcome"]
    search_fields = ["id", "order_reference", "outcome", "currency"]

    @extend_schema(tags=["Backoffice"], summary="Search and page simulated payments",
                   responses={200: StaffPaymentSerializer(many=True), **ACCESS_ERRORS})
    def get(self, request, *args, **kwargs):
        """Return a page of recorded mock payments."""
        return super().get(request, *args, **kwargs)


class StaffReceiptsView(StaffListView):
    """List issued receipts with their snapshots and customer emails."""

    queryset = Receipt.objects.select_related("order__customer").prefetch_related("order__lines").order_by("-issued_at", "pk")
    serializer_class = StaffReceiptSerializer
    search_fields = ["id", "order__id", "payment_reference", "order__customer__email"]

    @extend_schema(tags=["Backoffice"], summary="Search and page issued receipts",
                   responses={200: StaffReceiptSerializer(many=True), **ACCESS_ERRORS})
    def get(self, request, *args, **kwargs):
        """Return a page of receipts for read-only inspection."""
        return super().get(request, *args, **kwargs)
