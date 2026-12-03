"""Store customer carts, order snapshots, and receipts."""

import uuid

from django.conf import settings
from django.db import models


class Order(models.Model):
    """Use one editable cart per customer and freeze it when checkout starts."""

    class State(models.TextChoices):
        CART = "cart", "Cart"
        PENDING = "pending", "Pending payment"
        PAID = "paid", "Paid"
        DECLINED = "declined", "Declined"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    state = models.CharField(max_length=10, choices=State.choices, default=State.CART)
    checkout_key = models.UUIDField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default="GBP")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["customer"], condition=models.Q(state="cart"), name="orders_one_cart_per_customer",
            ),
            models.UniqueConstraint(fields=["customer", "checkout_key"], name="orders_unique_checkout_key"),
        ]


class OrderLine(models.Model):
    """Record a quantity and preserve item details after checkout begins."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    variant = models.ForeignKey(
        "catalog.ProductVariant", null=True, on_delete=models.SET_NULL, related_name="order_lines",
    )
    quantity = models.PositiveIntegerField()
    sku = models.CharField(max_length=100)
    product_name = models.CharField(max_length=200)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        ordering = ("id",)
        constraints = [
            models.UniqueConstraint(fields=["order", "variant"], name="orders_unique_variant_per_order"),
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="orders_positive_line_quantity"),
        ]


class Receipt(models.Model):
    """Record one receipt per paid order using the frozen order lines."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name="receipt")
    payment_reference = models.UUIDField(unique=True)
    total = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3)
    issued_at = models.DateTimeField(auto_now_add=True)
