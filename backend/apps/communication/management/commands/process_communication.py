"""Process durable stock events and reconcile availability after silent hold expiry."""

import time

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import ProductVariant
from apps.inventory.availability_events import observe_availability
from apps.inventory.repository import InventoryRepository

from ...identity import account_key, active_admins
from ...models import PendingStockEvent
from ...service import notify


@transaction.atomic
def process_stock_event():
    """Publish one event and remove it only when inbox writes commit."""
    event = PendingStockEvent.objects.select_for_update(skip_locked=True).order_by("created_at", "pk").first()
    if not event:
        return False
    kind = "stock.low" if event.available else "stock.out"
    label = "Low stock" if event.available else "Out of stock"
    notify(
        (account_key(admin) for admin in active_admins()), f"stock.{event.pk}", kind,
        f"{label} for {event.sku}"[:160],
        {"variant_id": event.variant_id, "sku": event.sku, "available": event.available},
    )
    event.delete()
    return True


class Command(BaseCommand):
    """Run a scheduled pass or continuously drain events in a dedicated process."""

    help = "Reconcile stock availability and publish up to 1000 pending stock alerts."

    def add_arguments(self, parser):
        """Allow a continuous worker for timely delivery between reconciliations."""
        parser.add_argument("--watch", action="store_true", help="Drain the outbox every two seconds.")

    def handle(self, *args, **options):
        """Reconcile expirations every minute independently of faster outbox polling."""
        next_reconcile = 0
        try:
            while True:
                if time.monotonic() >= next_reconcile:
                    self.reconcile()
                    next_reconcile = time.monotonic() + 60
                for _ in range(1000):
                    if not process_stock_event():
                        break
                if not options["watch"]:
                    return
                time.sleep(2)
        except KeyboardInterrupt:
            return

    def reconcile(self):
        """Use short per-variant locks to observe availability after hold expiry."""
        variants = InventoryRepository.active_variants().order_by("pk").values_list("pk", flat=True)
        for variant_id in variants.iterator():
            with transaction.atomic():
                variant = ProductVariant.objects.select_for_update().filter(pk=variant_id).first()
                if variant:
                    observe_availability(variant)
