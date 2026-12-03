"""Translate existing domain transitions into durable communication records."""

from django.dispatch import receiver

from backend.domain_events import checkout_changed, stock_became_constrained

from .models import PendingStockEvent
from .service import notify


@receiver(stock_became_constrained, dispatch_uid="communication.stock")
def queue_stock_alert(sender, *, variant_id, sku, available, **kwargs):
    """Preserve a stock transition inside the transaction that changed inventory."""
    PendingStockEvent.objects.create(variant_id=variant_id, sku=sku, available=available)


@receiver(checkout_changed, dispatch_uid="communication.checkout")
def customer_lifecycle_alerts(sender, *, customer_id, order_id, state, payment=None, **kwargs):
    """Create customer-only alerts for committed checkout, order, and payment changes."""
    recipient = [f"user.{customer_id}"]
    order_data = {"order_id": str(order_id), "state": state}
    if state == "pending":
        notify(recipient, f"checkout.{order_id}.pending", "checkout.started", "Checkout started", order_data)
        return
    if payment is not None:
        payment_id, outcome = payment
        notify(recipient, f"payment.{payment_id}", f"payment.{outcome}", f"Payment {outcome}", {
            **order_data, "payment_id": str(payment_id), "outcome": outcome,
        })
    if state in {"paid", "declined"}:
        notify(recipient, f"order.{order_id}.{state}", f"order.{state}", f"Order {state}", order_data)
    else:
        notify(recipient, f"checkout.{order_id}.{state}", f"checkout.{state}", f"Checkout {state}", order_data)
