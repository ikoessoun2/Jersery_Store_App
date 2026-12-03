"""Mount the start, mock payment, and cancellation commands."""

from django.urls import path

from .views import CheckoutCancelView, CheckoutCompleteView, CheckoutStartView


urlpatterns = [
    path("", CheckoutStartView.as_view(), name="checkout-start"),
    path("<uuid:order_id>/complete/", CheckoutCompleteView.as_view(), name="checkout-complete"),
    path("<uuid:order_id>/cancel/", CheckoutCancelView.as_view(), name="checkout-cancel"),
]
