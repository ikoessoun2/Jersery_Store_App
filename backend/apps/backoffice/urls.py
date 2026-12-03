"""Mount administrator workflow reads under the admin API prefix."""

from django.urls import path

from .views import DashboardView, StaffOrdersView, StaffPaymentsView, StaffReceiptsView, StaffStockView


urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="backoffice-dashboard"),
    path("inventory/", StaffStockView.as_view(), name="backoffice-inventory"),
    path("orders/", StaffOrdersView.as_view(), name="backoffice-orders"),
    path("payments/", StaffPaymentsView.as_view(), name="backoffice-payments"),
    path("receipts/", StaffReceiptsView.as_view(), name="backoffice-receipts"),
]
