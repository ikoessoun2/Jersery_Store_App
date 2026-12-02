"""Register account management, profile, and password recovery routes."""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .password_reset_views import PasswordResetConfirmView, PasswordResetRequestView
from .views import AdminUserViewSet, CustomerUserViewSet, OwnProfileView

app_name = "users"
router = DefaultRouter()
router.register("admin", AdminUserViewSet, basename="admin")
router.register("customer", CustomerUserViewSet, basename="customer")

urlpatterns = [
    path("me/", OwnProfileView.as_view(), name="own-profile"),
    path("", include(router.urls)),
]

# The project mounts these account recovery routes at the root for existing clients.
password_reset_urlpatterns = [
    path("password-reset/", PasswordResetRequestView.as_view(), name="password_reset"),
    path(
        "password-reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
]