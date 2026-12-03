"""Serve availability, administrator stock counts, and stock adjustments."""

from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.permissions import IsAdministrator

from .repository import InventoryRepository
from .serializer import (
    AdjustmentRequestSerializer,
    AdjustmentSerializer,
    AvailabilitySerializer,
    StockSerializer,
)
from .service import InventoryService


NOT_FOUND = OpenApiResponse(description="The variant is missing or belongs to a deleted product.")
UNAUTHENTICATED = OpenApiResponse(description="A valid access cookie is required.")
FORBIDDEN = OpenApiResponse(description="Only administrators can access exact stock and adjustments.")


class AvailabilityView(APIView):
    """Allow public access to an active variant's in-stock flag."""

    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Inventory: Availability"], summary="Read public stock availability",
        description="Available units exclude live checkout reservations.",
        responses={200: AvailabilitySerializer, 401: UNAUTHENTICATED, 404: NOT_FOUND},
    )
    def get(self, request, variant_id):
        """Return the stock flag for one variant without creating an inventory record."""
        quantity = InventoryRepository.get_available_quantity(variant_id)
        return Response(AvailabilitySerializer({
            "variant_id": variant_id, "in_stock": quantity > 0,
        }).data)


class StockView(APIView):
    """Expose exact stock counts to administrators only."""

    permission_classes = [IsAdministrator]

    @extend_schema(
        tags=["Inventory: Stock Management"], summary="Read exact stock on hand",
        responses={200: StockSerializer, 401: UNAUTHENTICATED, 403: FORBIDDEN, 404: NOT_FOUND},
    )
    def get(self, request, variant_id):
        """Return zero when an active variant has no inventory row."""
        quantity = InventoryRepository.get_quantity(variant_id)
        return Response(StockSerializer({"variant_id": variant_id, "quantity": quantity}).data)


class AdjustmentView(APIView):
    """Accept stock movements from administrators and replay identical retries."""

    permission_classes = [IsAdministrator]

    @extend_schema(
        tags=["Inventory: Stock Management"],
        summary="Record an inventory adjustment",
        request=AdjustmentRequestSerializer,
        responses={
            200: AdjustmentSerializer,
            201: AdjustmentSerializer,
            400: OpenApiResponse(description="The adjustment payload is invalid."),
            401: UNAUTHENTICATED,
            403: FORBIDDEN,
            404: NOT_FOUND,
            409: OpenApiResponse(description="The resulting balance or idempotency key conflicts."),
        },
    )
    def post(self, request, variant_id):
        """Record one adjustment or return the previously committed result."""
        serializer = AdjustmentRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        adjustment, created = InventoryService.adjust(
            variant_id=variant_id, actor=request.user, **serializer.validated_data,
        )
        code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(AdjustmentSerializer(adjustment).data, status=code)