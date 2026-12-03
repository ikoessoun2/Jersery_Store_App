"""Define public stock flags, administrator balances, and adjustment payloads."""

from rest_framework import serializers

from .models import InventoryAdjustment
from .service import MAX_QUANTITY


class AvailabilitySerializer(serializers.Serializer):
    """Expose whether an active variant has any stock without exposing its count."""

    variant_id = serializers.IntegerField()
    in_stock = serializers.BooleanField()


class StockSerializer(serializers.Serializer):
    """Expose the exact stock count to an administrator."""

    variant_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=0)


class AdjustmentRequestSerializer(serializers.Serializer):
    """Validate a signed adjustment, audit reason, and retry key."""

    delta = serializers.IntegerField(min_value=-MAX_QUANTITY, max_value=MAX_QUANTITY)
    reason = serializers.CharField(max_length=255)
    idempotency_key = serializers.UUIDField()

    def validate_delta(self, value):
        """Reject a movement that leaves the stock quantity unchanged."""
        if value == 0:
            raise serializers.ValidationError("Enter a nonzero adjustment.")
        return value


class AdjustmentSerializer(serializers.ModelSerializer):
    """Return the stored movement and its original resulting balance."""

    variant_id = serializers.IntegerField(read_only=True)
    created_by_id = serializers.IntegerField(read_only=True)
    quantity = serializers.IntegerField(source="resulting_quantity", read_only=True)

    class Meta:
        model = InventoryAdjustment
        fields = (
            "id", "variant_id", "created_by_id", "delta", "reason",
            "quantity", "idempotency_key", "created_at",
        )
        read_only_fields = fields