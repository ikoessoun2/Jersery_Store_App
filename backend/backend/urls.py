"""Mount the site's browser pages, API routes, and OpenAPI reference."""

from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

from apps.home.csrf import CsrfTokenView
from apps.users.urls import password_reset_urlpatterns


urlpatterns = [
    # Browser entry points and root-level session and recovery URLs.
    path("admin/", admin.site.urls),
    path("", include("apps.home.urls")),
    path("", include(password_reset_urlpatterns)),
    # Live API documentation.
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/swagger/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/docs/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # Application APIs.
    path("api/csrf/", CsrfTokenView.as_view(), name="browser-csrf"),
    path("api/communication/", include("apps.communication.urls")),
    path("api/", include("apps.catalog.urls")),
    path("api/admin/", include("apps.backoffice.urls")),
    path("api/users/", include("apps.users.urls", namespace="users")),
    path("api/", include("apps.inventory.urls")),
    path("api/orders/", include("apps.orders.urls")),
    path("api/checkout/", include("apps.checkout.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
