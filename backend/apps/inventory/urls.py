"""Mount public availability and administrator-owned inventory routes."""

from django.urls import path

from .views import AdjustmentView, AvailabilityView, StockView


urlpatterns = [
    path(
        "product-variants/<int:variant_id>/availability/",
        AvailabilityView.as_view(), name="variant-availability",
    ),
    path("inventory/<int:variant_id>/", StockView.as_view(), name="inventory-stock"),
    path(
        "inventory/<int:variant_id>/adjustments/",
        AdjustmentView.as_view(), name="inventory-adjustment",
    ),
]