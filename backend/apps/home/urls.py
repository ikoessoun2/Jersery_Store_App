from django.urls import path
from .views import LoginView, LogoutView, home, official_docs
from .views import TokenRefreshCookieView

urlpatterns = [
    path("", home, name="home"),
        path(
        "official-docs/",
        official_docs,
        name="official-docs",
    ),
    path(
        "official-docs/<path:page>",
        official_docs,
        name="official-docs-page",
    ),
    path("login/", 
         LoginView.as_view(), 
         name="login"
         
    ),
    path(
        "token/refresh/",
        TokenRefreshCookieView.as_view(),
        name="token_refresh",
    ),
    path(
        "token/logout/",
        LogoutView.as_view(),
        name="token_logout",
    ),
]