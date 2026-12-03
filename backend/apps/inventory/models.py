"""Store stock balances and an audit record for each adjustment."""

from django.conf import settings
from django.db import models


class StockAlertState(models.Model):
    """Remember the last availability band evaluated for a catalog variant."""

    variant = models.OneToOneField("catalog.ProductVariant", primary_key=True, on_delete=models.CASCADE)
    band = models.PositiveSmallIntegerField()


class Inventory(models.Model):
    """Store the current non-negative quantity for a single catalog variant."""

    variant = models.OneToOneField(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="inventory",
    )
    quantity = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        """Display the product name, variant SKU, and current quantity."""
        return f"{self.variant.product.name} - {self.variant.sku} - {self.quantity}"


class InventoryAdjustment(models.Model):
    """Record the actor, reason, and resulting balance of a committed movement."""

    variant = models.ForeignKey(
        "catalog.ProductVariant", on_delete=models.PROTECT, related_name="stock_adjustments",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="stock_adjustments",
    )
    delta = models.IntegerField()
    reason = models.CharField(max_length=255)
    resulting_quantity = models.PositiveIntegerField()
    idempotency_key = models.UUIDField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["idempotency_key"], name="inventory_unique_adjustment_key",
            ),
            models.CheckConstraint(
                condition=~models.Q(delta=0), name="inventory_nonzero_adjustment_delta",
            ),
        ]

class InventoryReservation(models.Model):
    """Track an order's temporary hold and its eventual stock deduction."""

    class State(models.TextChoices):
        HELD = "held", "Held"
        CONSUMED = "consumed", "Consumed"
        RELEASED = "released", "Released"

    order_reference = models.UUIDField(db_index=True)
    variant = models.ForeignKey(
        "catalog.ProductVariant", on_delete=models.PROTECT, related_name="stock_reservations",
    )
    quantity = models.PositiveIntegerField()
    expires_at = models.DateTimeField()
    state = models.CharField(max_length=8, choices=State.choices, default=State.HELD)
    consumed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["order_reference", "variant"], name="inventory_unique_order_hold",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gt=0), name="inventory_positive_hold_quantity",
            ),
        ]
