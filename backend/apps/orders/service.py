"""Manage customer-owned carts and issue receipts from frozen orders."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework.exceptions import NotFound

from apps.catalog.models import ProductVariant

from .models import Order, OrderLine, Receipt


class OrderService:
    """Own the order and receipt writes used by the API and checkout coordinator."""

    @staticmethod
    def lock_customer(customer_id):
        """Serialize cart edits and checkout start for one customer."""
        get_user_model().objects.select_for_update().get(pk=customer_id)

    @staticmethod
    def get_cart(customer, *, with_lines=True):
        """Return the current cart without creating a record on a GET."""
        carts = Order.objects.filter(customer=customer, state=Order.State.CART)
        if with_lines:
            carts = carts.prefetch_related("lines")
        return carts.first()

    @classmethod
    @transaction.atomic
    def set_line(cls, customer, variant_id, quantity):
        """Set the requested quantity. Zero removes the item from the editable cart."""
        cls.lock_customer(customer.pk)
        cart = cls.get_cart(customer, with_lines=False)
        if quantity == 0:
            if cart is not None:
                cart.lines.filter(variant_id=variant_id).delete()
                cls.update_total(cart)
            return cart

        variant = ProductVariant.objects.select_related("product").select_for_update(of=("self",)).filter(
            pk=variant_id, product__deleted=False,
        ).first()
        if variant is None:
            raise NotFound("Variant not found.")
        if cart is None:
            cart = Order.objects.create(customer=customer)
        OrderLine.objects.update_or_create(
            order=cart, variant=variant,
            defaults={
                "quantity": quantity, "sku": variant.sku, "product_name": variant.product.name,
                "unit_price": variant.price,
            },
        )
        cls.update_total(cart)
        return cart

    @staticmethod
    def update_total(order):
        """Recalculate the order total from its line snapshots."""
        order.total = sum((line.unit_price * line.quantity for line in order.lines.all()), Decimal("0.00"))
        order.save(update_fields=["total"])

    @staticmethod
    def get_order(customer, order_id, *, lock=False):
        """Resolve a checkout order without disclosing another customer's records."""
        orders = Order.objects.filter(customer=customer, pk=order_id).exclude(state=Order.State.CART)
        if lock:
            orders = orders.select_for_update()
        order = orders.first()
        if order is None:
            raise NotFound("Order not found.")
        return order

    @staticmethod
    def create_receipt(order, payment_reference):
        """Issue a receipt with the order's frozen amount and currency."""
        return Receipt.objects.create(
            order=order, payment_reference=payment_reference, total=order.total, currency=order.currency,
        )
