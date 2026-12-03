"""Mount the customer cart, order, and receipt endpoints."""

from django.urls import path

from .views import CartLineView, CartView, OrderHistoryView, OrderView, ReceiptView


urlpatterns = [
    path("", OrderHistoryView.as_view(), name="order-history"),
    path("cart/", CartView.as_view(), name="order-cart"),
    path("cart/lines/<int:variant_id>/", CartLineView.as_view(), name="order-cart-line"),
    path("<uuid:order_id>/", OrderView.as_view(), name="order-detail"),
    path("<uuid:order_id>/receipt/", ReceiptView.as_view(), name="order-receipt"),
]
