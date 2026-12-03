"""Represent operational data without exposing account credentials."""

from rest_framework import serializers

from apps.orders.models import Order
from apps.orders.serializer import OrderSerializer, ReceiptSerializer
from apps.payments.models import Payment


class StaffOrderSerializer(OrderSerializer):
    """Add customer identity and receipt availability to the order snapshot."""

    customer_email = serializers.EmailField(source="customer.email")
    receipt_id = serializers.UUIDField(source="receipt.pk", default=None, allow_null=True)

    class Meta(OrderSerializer.Meta):
        fields = (*OrderSerializer.Meta.fields, "customer_email", "created_at", "receipt_id")


class StaffReceiptSerializer(ReceiptSerializer):
    """Add the customer email so operators can trace a receipt."""

    customer_email = serializers.EmailField(source="order.customer.email")

    class Meta(ReceiptSerializer.Meta):
        fields = (*ReceiptSerializer.Meta.fields, "customer_email")


class StaffPaymentSerializer(serializers.ModelSerializer):
    """Expose only fields stored by the local payment simulator."""

    class Meta:
        model = Payment
        fields = ("id", "order_reference", "outcome", "amount", "currency", "created_at")


class StaffStockSerializer(serializers.Serializer):
    """Show every active variant including variants with no stock row."""

    variant_id = serializers.IntegerField(source="pk")
    sku = serializers.CharField()
    product = serializers.CharField(source="product.name")
    size = serializers.CharField(source="size.name")
    quantity = serializers.IntegerField(source="stock_quantity")
    reserved = serializers.IntegerField(source="reserved_quantity")
    available = serializers.IntegerField()


class CurrencyAmountSerializer(serializers.Serializer):
    """Keep simulated totals grouped by their stored currency."""

    currency = serializers.CharField()
    amount = serializers.DecimalField(max_digits=24, decimal_places=2)


class DailyActivitySerializer(serializers.Serializer):
    """Represent one UTC calendar day in the dashboard activity series."""

    date = serializers.DateField()
    orders = serializers.IntegerField()
    paid = serializers.IntegerField()


class DashboardSerializer(serializers.Serializer):
    """Document the dashboard aggregates and recent order records."""

    categories = serializers.IntegerField()
    sizes = serializers.IntegerField()
    products = serializers.IntegerField()
    variants = serializers.IntegerField()
    customers = serializers.IntegerField()
    orders = serializers.IntegerField()
    paid_orders = serializers.IntegerField()
    available_units = serializers.IntegerField()
    low_stock_variants = serializers.IntegerField()
    out_of_stock_variants = serializers.IntegerField()
    simulated_revenue = CurrencyAmountSerializer(many=True)
    order_activity = DailyActivitySerializer(many=True)
    recent_orders = StaffOrderSerializer(many=True)
