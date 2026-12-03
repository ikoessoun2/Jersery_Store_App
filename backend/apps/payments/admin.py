"""Display recorded mock payments for operational inspection."""

from django.contrib import admin

from backend.admin import ReadOnlyAdmin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(ReadOnlyAdmin):
    """Search simulated results by payment and order identifiers."""

    list_display = ("id", "order_reference", "outcome", "amount", "currency", "created_at")
    list_filter = ("outcome", "currency")
    search_fields = ("=id", "=order_reference")
    date_hierarchy = "created_at"
