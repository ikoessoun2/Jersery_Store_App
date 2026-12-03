"""Represent editable carts, checkout orders, and issued receipts."""

from rest_framework import serializers

from .models import Order, OrderLine, Receipt


class CartLineWriteSerializer(serializers.Serializer):
    """Accept the new quantity for the variant in the URL."""

    quantity = serializers.IntegerField(min_value=0, max_value=10_000)


class OrderLineSerializer(serializers.ModelSerializer):
    """Expose the line details captured for the cart or frozen order."""

    variant_id = serializers.IntegerField(allow_null=True)

    class Meta:
        model = OrderLine
        fields = ("variant_id", "quantity", "sku", "product_name", "unit_price")


class OrderSerializer(serializers.ModelSerializer):
    """Serialize the order state, total, captured lines, and reservation expiry."""

    lines = OrderLineSerializer(many=True)

    class Meta:
        model = Order
        fields = ("id", "state", "lines", "total", "currency", "expires_at")


class CartSerializer(OrderSerializer):
    """Represent an absent cart as an empty cart with no assigned ID."""

    id = serializers.UUIDField(allow_null=True)


class OrderHistorySerializer(serializers.ModelSerializer):
    """Summarize a customer's checkout orders without loading their line items."""

    class Meta:
        model = Order
        fields = ("id", "state", "total", "currency", "created_at", "expires_at")


class ReceiptSerializer(serializers.ModelSerializer):
    """Return immutable receipt details and the corresponding order lines."""

    order_id = serializers.UUIDField()
    lines = OrderLineSerializer(source="order.lines", many=True)

    class Meta:
        model = Receipt
        fields = ("id", "order_id", "payment_reference", "total", "currency", "issued_at", "lines")
