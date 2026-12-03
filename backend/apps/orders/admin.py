"""Display carts, orders, their items, and issued receipts."""

from django.contrib import admin

from backend.admin import ReadOnlyAdmin
from .models import Order, OrderLine, Receipt


class OrderLineInline(admin.TabularInline):
    """Show the captured item records on the order detail page."""

    model = OrderLine
    fields = ("variant", "sku", "product_name", "quantity", "unit_price")
    readonly_fields = fields
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        """Prevent staff from adding order lines outside checkout."""
        return False

    def has_change_permission(self, request, obj=None):
        """Prevent staff from editing captured prices or quantities."""
        return False


@admin.register(Order)
class OrderAdmin(ReadOnlyAdmin):
    """Show customer, lifecycle state, totals, and item details."""

    list_display = ("id", "customer", "state", "total", "currency", "created_at")
    list_filter = ("state", "currency")
    list_select_related = ("customer",)
    search_fields = ("=id", "customer__email")
    date_hierarchy = "created_at"
    inlines = (OrderLineInline,)


@admin.register(Receipt)
class ReceiptAdmin(ReadOnlyAdmin):
    """Expose issued receipts and their associated payment references."""

    list_display = ("id", "order", "payment_reference", "total", "currency", "issued_at")
    search_fields = ("=id", "=order__id", "=payment_reference")
    date_hierarchy = "issued_at"
