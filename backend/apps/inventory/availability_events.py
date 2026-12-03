"""Evaluate stock threshold transitions at Inventory's transaction boundary."""

from backend.domain_events import stock_became_constrained

from .models import StockAlertState
from .repository import InventoryRepository


def observe_availability(variant):
    """Record availability while the caller holds the variant lock.

    Higher bands are healthier. Initial observation establishes a baseline,
    recovery arms the next alert, and only a drop produces a new event.
    """
    available = InventoryRepository.with_availability().filter(pk=variant.pk).values_list(
        "available", flat=True,
    ).first()
    if available is None:
        return
    band = 0 if available <= 0 else 1 if available <= 5 else 2
    state, created = StockAlertState.objects.get_or_create(variant=variant, defaults={"band": band})
    if created or state.band == band:
        return
    previous = state.band
    state.band = band
    state.save(update_fields=["band"])
    if band < previous:
        stock_became_constrained.send(
            sender=StockAlertState, variant_id=variant.pk, sku=variant.sku, available=max(0, available),
        )
