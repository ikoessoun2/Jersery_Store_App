"""Route the frontend, handbook, and session endpoints."""

from django.urls import path

from .views import LoginView, LogoutView, TokenRefreshCookieView, frontend_docs, home, official_docs


urlpatterns = [
    path("", home, name="home"),
    path("official-docs/", official_docs, name="official-docs"),
    path("official-docs/<path:page>", official_docs, name="official-docs-page"),
    path("frontend-docs/", frontend_docs, name="frontend-docs"),
    path("frontend-docs/<path:page>", frontend_docs, name="frontend-docs-page"),
    path("login/", LoginView.as_view(), name="login"),
    path("token/refresh/", TokenRefreshCookieView.as_view(), name="token_refresh"),
    path("token/logout/", LogoutView.as_view(), name="token_logout"),
]
