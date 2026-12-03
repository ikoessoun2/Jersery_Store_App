"""Expose the checkout coordinator to signed-in customers."""

from django.conf import settings
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.orders.models import Order
from apps.orders.serializer import OrderSerializer
from backend.api import CUSTOMER_ERRORS, OWNED_RECORD_NOT_FOUND
from apps.users.permissions import IsCustomer

from .serializer import CheckoutStartSerializer, MockPaymentOutcomeSerializer
from .service import CheckoutService


CONFLICT = OpenApiResponse(description="Stock is unavailable or the order cannot make this transition.")
INVALID = OpenApiResponse(description="Invalid checkout input or an empty cart.")


MOCK_DISABLED = OpenApiResponse(description="The local payment simulator is disabled.")


class MockCheckoutUnavailable(APIException):
    """Report that this deployment has no mock payment workflow."""

    status_code = 503
    default_detail = "Mock checkout is disabled."
    default_code = "mock_checkout_disabled"


class MockCheckoutView(APIView):
    """Require a customer session and an explicitly enabled simulator."""

    permission_classes = [IsCustomer]

    def initial(self, request, *args, **kwargs):
        """Reject simulator commands before they can create holds or payments."""
        super().initial(request, *args, **kwargs)
        if not settings.CHECKOUT_MOCK_PAYMENTS_ENABLED:
            raise MockCheckoutUnavailable()


class CheckoutStartView(MockCheckoutView):
    """Reserve a customer's cart for a limited period."""

    @extend_schema(
        tags=["Checkout"], summary="Start checkout and reserve stock",
        request=CheckoutStartSerializer,
        responses={200: OrderSerializer, 201: OrderSerializer, 400: INVALID, 409: CONFLICT, 503: MOCK_DISABLED, **CUSTOMER_ERRORS},
    )
    def post(self, request):
        """Return the new pending order or the result of an earlier identical start."""
        serializer = CheckoutStartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order, created = CheckoutService.start(request.user, serializer.validated_data["idempotency_key"])
        code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(OrderSerializer(order).data, status=code)


class CheckoutCompleteView(MockCheckoutView):
    """Run the local payment simulator for an owned order."""

    @extend_schema(
        tags=["Checkout"], summary="Simulate the payment result",
        request=MockPaymentOutcomeSerializer,
        responses={
            200: OrderSerializer, 400: INVALID, 404: OWNED_RECORD_NOT_FOUND, 409: CONFLICT, 503: MOCK_DISABLED, **CUSTOMER_ERRORS,
        },
    )
    def post(self, request, order_id):
        """Commit the simulated result without accepting payment credentials."""
        serializer = MockPaymentOutcomeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = CheckoutService.complete(request.user, order_id, serializer.validated_data["outcome"])
        if order.state == Order.State.EXPIRED:
            return Response({"detail": "The stock reservation expired."}, status=status.HTTP_409_CONFLICT)
        return Response(OrderSerializer(order).data)


class CheckoutCancelView(APIView):
    """Allow the owner to cancel an unpaid order."""

    permission_classes = [IsCustomer]

    @extend_schema(
        tags=["Checkout"], summary="Cancel checkout and release stock",
        request=None,
        responses={200: OrderSerializer, 404: OWNED_RECORD_NOT_FOUND, 409: CONFLICT, **CUSTOMER_ERRORS},
    )
    def post(self, request, order_id):
        """Return the cancelled order after releasing its holds."""
        return Response(OrderSerializer(CheckoutService.cancel(request.user, order_id)).data)
