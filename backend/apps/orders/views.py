"""Serve customer-owned carts, orders, and receipts."""

from django_filters.rest_framework import DjangoFilterBackend, FilterSet, ChoiceFilter
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework.generics import ListAPIView
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.users.permissions import IsCustomer
from backend.api import CUSTOMER_ERRORS, OWNED_RECORD_NOT_FOUND
from backend.pagination import AdministrativePagination

from .models import Order, Receipt
from .serializer import CartLineWriteSerializer, CartSerializer, OrderHistorySerializer, OrderSerializer, ReceiptSerializer
from .service import OrderService



def cart_data(cart):
    """Serialize the current cart or return the empty-cart representation."""
    if cart is None:
        return {"id": None, "state": Order.State.CART, "lines": [], "total": "0.00",
                "currency": "GBP", "expires_at": None}
    return CartSerializer(cart).data


class OrderHistoryFilter(FilterSet):
    """Allow a shopper to filter only the states shown in order history."""

    state = ChoiceFilter(choices=[choice for choice in Order.State.choices if choice[0] != Order.State.CART])


@extend_schema_view(get=extend_schema(tags=["Orders"], summary="List your orders"))
class OrderHistoryView(ListAPIView):
    """List only the signed-in customer's checkout orders, newest first."""

    permission_classes = [IsCustomer]
    serializer_class = OrderHistorySerializer
    pagination_class = AdministrativePagination
    filter_backends = [DjangoFilterBackend]
    filterset_class = OrderHistoryFilter
    queryset = Order.objects.none()

    def get_queryset(self):
        """Filter by ownership before applying the requested order state."""
        return Order.objects.filter(customer=self.request.user).exclude(state=Order.State.CART).order_by(
            "-created_at", "-pk",
        )


class CartView(APIView):
    """Allow a customer to inspect their editable cart."""

    permission_classes = [IsCustomer]

    @extend_schema(tags=["Cart"], summary="Read your cart", responses={200: CartSerializer, **CUSTOMER_ERRORS})
    def get(self, request):
        """Return the customer's cart without creating one."""
        return Response(cart_data(OrderService.get_cart(request.user)))


class CartLineView(APIView):
    """Allow a customer to replace or remove a variant's cart quantity."""

    permission_classes = [IsCustomer]

    @extend_schema(
        tags=["Cart"], summary="Set an item quantity in your cart",
        request=CartLineWriteSerializer,
        responses={
            200: CartSerializer, 400: OpenApiResponse(description="Invalid quantity."),
            404: OWNED_RECORD_NOT_FOUND, **CUSTOMER_ERRORS,
        },
    )
    def put(self, request, variant_id):
        """Store the desired quantity. Zero removes the line."""
        serializer = CartLineWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart = OrderService.set_line(request.user, variant_id, serializer.validated_data["quantity"])
        return Response(cart_data(cart))


class OrderView(APIView):
    """Protect each order by customer ownership."""

    permission_classes = [IsCustomer]

    @extend_schema(
        tags=["Orders and Receipts"], summary="Read your order",
        responses={200: OrderSerializer, 404: OWNED_RECORD_NOT_FOUND, **CUSTOMER_ERRORS},
    )
    def get(self, request, order_id):
        """Return one of the customer's checkout orders."""
        return Response(OrderSerializer(OrderService.get_order(request.user, order_id)).data)


class ReceiptView(APIView):
    """Expose only receipts issued for orders belonging to the customer."""

    permission_classes = [IsCustomer]

    @extend_schema(
        tags=["Orders and Receipts"], summary="Read your order receipt",
        responses={200: ReceiptSerializer, 404: OWNED_RECORD_NOT_FOUND, **CUSTOMER_ERRORS},
    )
    def get(self, request, order_id):
        """Return the stored receipt, or 404 before one has been issued."""
        order = OrderService.get_order(request.user, order_id)
        try:
            receipt = order.receipt
        except Receipt.DoesNotExist as exc:
            raise NotFound("Receipt not found.") from exc
        return Response(ReceiptSerializer(receipt).data)
