"""Translate operator stock buckets into availability filters."""

from django_filters import rest_framework as filters

from apps.catalog.models import ProductVariant


class StockFilter(filters.FilterSet):
    """Filter the annotated available count before pagination."""

    stock_status = filters.ChoiceFilter(
        choices=(("in", "In stock"), ("low", "Low stock"), ("out", "Out of stock")),
        method="filter_stock_status",
    )

    class Meta:
        model = ProductVariant
        fields = ()

    def filter_stock_status(self, queryset, name, value):
        """Use the same mutually exclusive stock buckets as the dashboard."""
        if value == "low":
            return queryset.filter(available__range=(1, 5))
        if value == "out":
            return queryset.filter(available__lte=0)
        return queryset.filter(available__gt=5)
