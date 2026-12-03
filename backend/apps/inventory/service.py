"""Manage stock movements without calling other application services."""

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import APIException, ValidationError

from .availability_events import observe_availability
from .models import Inventory, InventoryAdjustment
from .repository import InventoryRepository


MAX_QUANTITY = 2_147_483_647
ADJUSTMENT_KEY_CONSTRAINT = "inventory_unique_adjustment_key"


class StockConflict(APIException):
    """Report a rejected movement or key reuse as HTTP 409."""

    status_code = 409
    default_code = "stock_conflict"


class InventoryService:
    """Coordinate stock balance and audit writes in a single transaction."""

    @classmethod
    def adjust(cls, *, variant_id, actor, delta, reason, idempotency_key):
        """Return the adjustment and whether it was created.

        Repeating an identical request returns the original history record.
        A conflicting key or invalid resulting balance leaves stock untouched.
        """
        if delta == 0:
            raise ValidationError({"delta": "Enter a nonzero adjustment."})

        try:
            with transaction.atomic():
                variant = InventoryRepository.lock_variant(variant_id)
                previous = InventoryAdjustment.objects.filter(idempotency_key=idempotency_key).first()
                if previous is not None:
                    return cls.replay(previous, variant_id, actor.pk, delta, reason), False

                stock, _ = Inventory.objects.get_or_create(variant=variant)
                quantity = stock.quantity + delta
                if not 0 <= quantity <= MAX_QUANTITY:
                    raise StockConflict("The adjustment would put stock outside the supported range.")

                # Holds are created under the same variant lock, so a manual
                # removal cannot take away stock already promised at checkout.
                if quantity < InventoryRepository.reserved_quantity(variant_id, timezone.now()):
                    raise StockConflict("The adjustment would remove stock reserved for checkout.")

                observe_availability(variant)
                stock.quantity = quantity
                stock.save(update_fields=["quantity", "updated_at"])
                adjustment = InventoryAdjustment.objects.create(
                    variant=variant, created_by=actor, delta=delta, reason=reason,
                    resulting_quantity=quantity, idempotency_key=idempotency_key,
                )
                observe_availability(variant)
                return adjustment, True
        except IntegrityError as exc:
            # Different variants can race on the same key. The losing transaction's
            # balance write has already rolled back when we read the committed winner.
            constraint = getattr(getattr(exc.__cause__, "diag", None), "constraint_name", None)
            if constraint != ADJUSTMENT_KEY_CONSTRAINT:
                raise
            previous = InventoryAdjustment.objects.get(idempotency_key=idempotency_key)
            return cls.replay(previous, variant_id, actor.pk, delta, reason), False

    @staticmethod
    def replay(adjustment, variant_id, actor_id, delta, reason):
        """Return the original result only for the same actor, variant, and input."""
        if (adjustment.variant_id, adjustment.created_by_id, adjustment.delta, adjustment.reason) != (
            variant_id, actor_id, delta, reason,
        ):
            raise StockConflict("This idempotency key has already been used for a different adjustment.")
        return adjustment
