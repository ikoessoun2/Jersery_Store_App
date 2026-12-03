"""Display stock movements without bypassing inventory service rules."""

from django.contrib import admin

from backend.admin import ReadOnlyAdmin
from .models import Inventory, InventoryAdjustment, InventoryReservation


@admin.register(Inventory)
class InventoryAdmin(ReadOnlyAdmin):
    """Show exact on-hand quantity for each variant."""

    list_display = ("variant", "quantity", "updated_at")
    list_select_related = ("variant__product",)
    search_fields = ("variant__sku",)


@admin.register(InventoryAdjustment)
class InventoryAdjustmentAdmin(ReadOnlyAdmin):
    """Expose the adjustment actor and stored ending balance."""

    list_display = ("variant", "delta", "resulting_quantity", "created_by", "created_at")
    list_select_related = ("variant__product", "created_by")
    search_fields = ("variant__sku", "created_by__email", "reason", "=idempotency_key")
    date_hierarchy = "created_at"


@admin.register(InventoryReservation)
class InventoryReservationAdmin(ReadOnlyAdmin):
    """Show holds and stock consumption by checkout order reference."""

    list_display = ("order_reference", "variant", "quantity", "state", "expires_at")
    list_filter = ("state",)
    list_select_related = ("variant__product",)
    search_fields = ("=order_reference", "variant__sku")
