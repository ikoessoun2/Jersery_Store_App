"""Reserve and settle stock for checkout without depending on order models."""

from django.db import transaction
from django.utils import timezone

from apps.catalog.models import ProductVariant

from .availability_events import observe_availability
from .models import Inventory, InventoryReservation
from .repository import InventoryRepository
from .service import StockConflict


class ReservationService:
    """Own checkout holds and preserve a stock movement record at settlement."""

    @staticmethod
    @transaction.atomic
    def reserve(order_reference, quantities, expires_at):
        """Lock variants in order and reserve every requested line or none."""
        variants = {
            variant.pk: variant
            for variant in InventoryRepository.active_variants().filter(
                pk__in=quantities,
            ).select_related("product").order_by("pk").select_for_update(of=("self",))
        }
        if set(variants) != set(quantities):
            raise StockConflict("A cart item is no longer available.")

        now = timezone.now()
        for variant_id, variant in variants.items():
            stock = InventoryRepository.get_quantity(variant_id)
            reserved = InventoryRepository.reserved_quantity(variant_id, now)
            if quantities[variant_id] > stock - reserved:
                raise StockConflict(f"Insufficient stock for {variant.sku}.")
            observe_availability(variant)

        InventoryReservation.objects.bulk_create([
            InventoryReservation(
                order_reference=order_reference, variant=variant, quantity=quantities[variant_id],
                expires_at=expires_at,
            )
            for variant_id, variant in variants.items()
        ])
        for variant in variants.values():
            observe_availability(variant)
        return variants

    @staticmethod
    @transaction.atomic
    def release(order_reference):
        """Release all outstanding holds for a terminal order without deducting stock."""
        holds = InventoryReservation.objects.filter(
            order_reference=order_reference, state=InventoryReservation.State.HELD,
        )
        variants = list(ProductVariant.objects.filter(
            pk__in=holds.values("variant_id"),
        ).order_by("pk").select_for_update())
        for variant in variants:
            observe_availability(variant)
        holds.update(state=InventoryReservation.State.RELEASED)
        for variant in variants:
            observe_availability(variant)

    @staticmethod
    @transaction.atomic
    def consume(order_reference):
        """Deduct held stock exactly once under the same locks used for adjustments."""
        reservations = list(InventoryReservation.objects.filter(
            order_reference=order_reference, state=InventoryReservation.State.HELD,
        ).order_by("variant_id"))
        # A hold already accepted at checkout remains valid if the product is later hidden.
        variants = list(ProductVariant.objects.filter(
            pk__in=[reservation.variant_id for reservation in reservations],
        ).order_by("pk").select_for_update())
        now = timezone.now()
        if not reservations or any(reservation.expires_at <= now for reservation in reservations):
            return False
        for variant in variants:
            observe_availability(variant)

        for reservation in reservations:
            stock = Inventory.objects.get(variant_id=reservation.variant_id)
            if stock.quantity < reservation.quantity:
                raise StockConflict("Reserved stock is no longer available.")
            stock.quantity -= reservation.quantity
            stock.save(update_fields=["quantity", "updated_at"])

        InventoryReservation.objects.filter(
            pk__in=[reservation.pk for reservation in reservations],
        ).update(state=InventoryReservation.State.CONSUMED, consumed_at=now)
        for variant in variants:
            observe_availability(variant)
        return True
