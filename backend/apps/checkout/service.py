"""Coordinate the local checkout workflow across independently owned records."""

from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from backend.domain_events import checkout_changed
from apps.inventory.reservations import ReservationService
from apps.inventory.service import StockConflict
from apps.orders.models import Order
from apps.orders.service import OrderService
from apps.payments.models import Payment
from apps.payments.service import MockPaymentService


HOLD_DURATION = timedelta(minutes=15)


def publish_checkout_state(order, payment=None):
    """Expose an order lifecycle fact inside the transaction that saved it."""
    checkout_changed.send(
        sender=CheckoutService, customer_id=order.customer_id, order_id=order.pk,
        state=order.state, payment=(payment.pk, payment.outcome) if payment else None,
    )


class CheckoutService:
    """Own transaction boundaries and lifecycle decisions for an order."""

    @staticmethod
    @transaction.atomic
    def start(customer, checkout_key):
        """Freeze the cart and hold its stock. Retrying a start returns the same order."""
        OrderService.lock_customer(customer.pk)
        existing = Order.objects.filter(customer=customer, checkout_key=checkout_key).first()
        if existing is not None:
            return existing, False
        order = OrderService.get_cart(customer)
        lines = list(order.lines.all()) if order is not None else []
        if not lines:
            raise ValidationError({"detail": "The cart is empty."})
        if any(line.variant_id is None for line in lines):
            raise StockConflict("A cart item is no longer available.")

        order.expires_at = timezone.now() + HOLD_DURATION
        variants = ReservationService.reserve(
            order.pk, {line.variant_id: line.quantity for line in lines}, order.expires_at,
        )
        for line in lines:
            variant = variants[line.variant_id]
            if variant.price < 0:
                raise StockConflict("A cart item has an invalid price.")
            line.sku = variant.sku
            line.product_name = variant.product.name
            line.unit_price = variant.price
            line.save(update_fields=["sku", "product_name", "unit_price"])

        order.state = Order.State.PENDING
        order.checkout_key = checkout_key
        order.save(update_fields=["state", "checkout_key", "expires_at"])
        OrderService.update_total(order)
        publish_checkout_state(order)
        return order, True

    @staticmethod
    @transaction.atomic
    def complete(customer, order_id, outcome):
        """Record a mock result and atomically settle stock, order, and receipt.

        Return the same terminal order on an identical retry. An expired
        order is committed as expired and the view then reports a conflict.
        """
        order = OrderService.get_order(customer, order_id, lock=True)
        if order.state in (Order.State.PAID, Order.State.DECLINED):
            payment = Payment.objects.get(order_reference=order.pk)
            if payment.outcome != outcome:
                raise StockConflict("This order already has a different payment result.")
            return order
        if order.state == Order.State.EXPIRED:
            return order
        if order.state != Order.State.PENDING:
            raise StockConflict("This order cannot be paid.")

        expired = order.expires_at <= timezone.now()
        if not expired and outcome == Payment.Outcome.APPROVED:
            expired = not ReservationService.consume(order.pk)
        if expired:
            ReservationService.release(order.pk)
            order.state = Order.State.EXPIRED
            order.save(update_fields=["state"])
            publish_checkout_state(order)
            return order

        payment = MockPaymentService.record(
            order_reference=order.pk, amount=order.total, currency=order.currency, outcome=outcome,
        )
        if outcome == Payment.Outcome.APPROVED:
            OrderService.create_receipt(order, payment.pk)
            order.state = Order.State.PAID
        else:
            ReservationService.release(order.pk)
            order.state = Order.State.DECLINED
        order.save(update_fields=["state"])
        publish_checkout_state(order, payment)
        return order

    @staticmethod
    @transaction.atomic
    def cancel(customer, order_id):
        """Release an unpaid order's holds. Repeating cancellation is safe."""
        order = OrderService.get_order(customer, order_id, lock=True)
        if order.state == Order.State.CANCELLED:
            return order
        if order.state != Order.State.PENDING:
            raise StockConflict("This order cannot be cancelled.")
        ReservationService.release(order.pk)
        order.state = Order.State.CANCELLED
        order.save(update_fields=["state"])
        publish_checkout_state(order)
        return order
