"""Query active variant stock without creating rows during reads."""

from django.db.models import OuterRef, Subquery, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework.exceptions import NotFound

from apps.catalog.models import ProductVariant

from .models import InventoryReservation


class InventoryRepository:
    """Resolve stock against the active catalog and provide a lock for writes."""

    @staticmethod
    def active_variants():
        """Return variants whose parent products are visible."""
        return ProductVariant.objects.filter(product__deleted=False)

    @classmethod
    def get_quantity(cls, variant_id):
        """Read quantity in one query. Return zero for an active variant without stock."""
        quantity = (
            cls.active_variants().filter(pk=variant_id)
            .annotate(stock_quantity=Coalesce("inventory__quantity", 0))
            .values_list("stock_quantity", flat=True).first()
        )
        if quantity is None:
            raise NotFound("Variant not found.")
        return quantity

    @classmethod
    def lock_variant(cls, variant_id):
        """Lock the active variant, including when its inventory row does not exist."""
        variant = cls.active_variants().select_for_update(of=("self",)).filter(pk=variant_id).first()
        if variant is None:
            raise NotFound("Variant not found.")
        return variant

    @staticmethod
    def active_reservations(now):
        """Return holds that still count toward available stock."""
        return InventoryReservation.objects.filter(
            state=InventoryReservation.State.HELD, expires_at__gt=now,
        )

    @classmethod
    def reserved_quantity(cls, variant_id, now):
        """Return the total currently held under the caller's variant lock."""
        holds = cls.active_reservations(now).filter(variant_id=variant_id)
        return holds.aggregate(quantity=Sum("quantity", default=0))["quantity"]

    @classmethod
    def with_availability(cls):
        """Annotate active variants with on-hand, held, and available quantities."""
        holds = (
            cls.active_reservations(timezone.now()).filter(variant_id=OuterRef("pk"))
            .values("variant_id").annotate(quantity=Sum("quantity")).values("quantity")
        )
        return cls.active_variants().annotate(
            stock_quantity=Coalesce("inventory__quantity", 0),
            reserved_quantity=Coalesce(Subquery(holds), 0),
            available=Coalesce("inventory__quantity", 0) - Coalesce(Subquery(holds), 0),
        )

    @classmethod
    def get_available_quantity(cls, variant_id):
        """Read on-hand and reserved quantities from a single database snapshot."""
        quantity = cls.with_availability().filter(pk=variant_id).values_list("available", flat=True).first()
        if quantity is None:
            raise NotFound("Variant not found.")
        return quantity
