"""Query administrative metrics from the applications that own the data."""

from datetime import UTC, datetime, time, timedelta

from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.catalog.repository import CatalogRepository
from apps.inventory.repository import InventoryRepository
from apps.orders.models import Order
from apps.payments.models import Payment
from apps.users.models import User


def operational_orders():
    """Return checkout orders only, with the data needed for administrative inspection."""
    return (
        Order.objects.exclude(state=Order.State.CART)
        .select_related("customer", "receipt").prefetch_related("lines")
        .order_by("-created_at", "pk")
    )


def daily_counts(queryset, start):
    """Count records by UTC creation date, excluding rows before the visible period."""
    return dict(
        queryset.filter(created_at__gte=start)
        .annotate(day=TruncDate("created_at", tzinfo=UTC))
        .values("day").annotate(total=Count("pk")).values_list("day", "total")
    )


def dashboard_metrics():
    """Collect on-hand availability, approved mock revenue, and seven days of activity."""
    orders = operational_orders()
    approved = Payment.objects.filter(outcome=Payment.Outcome.APPROVED)
    today = timezone.now().date()
    first_day = today - timedelta(days=6)
    start = datetime.combine(first_day, time.min, tzinfo=UTC)
    order_activity = daily_counts(orders, start)
    paid_activity = daily_counts(approved, start)
    stock = InventoryRepository.with_availability().aggregate(
        variants=Count("pk"),
        available_units=Sum("available", default=0),
        low_stock_variants=Count("pk", filter=Q(available__range=(1, 5))),
        out_of_stock_variants=Count("pk", filter=Q(available__lte=0)),
    )
    order_counts = orders.aggregate(
        orders=Count("pk"), paid_orders=Count("pk", filter=Q(state=Order.State.PAID)),
    )
    return {
        **stock, **order_counts,
        "categories": CatalogRepository.categories.count(),
        "sizes": CatalogRepository.sizes.count(),
        "products": CatalogRepository.products.count(),
        "customers": User.objects.filter(role=User.Role.CUSTOMER).count(),
        "simulated_revenue": approved.values("currency").annotate(amount=Sum("amount")).order_by("currency"),
        "order_activity": [
            {"date": day, "orders": order_activity.get(day, 0), "paid": paid_activity.get(day, 0)}
            for day in (first_day + timedelta(days=offset) for offset in range(7))
        ],
        "recent_orders": orders[:5],
    }
