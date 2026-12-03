from django.conf import settings
from rest_framework_simplejwt.authentication import JWTAuthentication
from drf_spectacular.extensions import OpenApiAuthenticationExtension


class CookieJWTAuthentication(JWTAuthentication):
    """
    Authenticate requests using an access token stored in an HttpOnly cookie.
    """

    def authenticate(self, request):
        access_token = request.COOKIES.get(settings.AUTH_COOKIE_ACCESS)

        if not access_token:
            return None

        validated_token = self.get_validated_token(
            access_token.encode("utf-8")
        )

        return self.get_user(validated_token), validated_token

    def authenticate_header(self, request):
        return "Bearer"

class CookieJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    """Describe where authenticated API clients send their JWT access token."""

    target_class = "apps.home.authentication.CookieJWTAuthentication"
    name = "cookieJWT"
    priority = 1

    def get_security_definition(self, auto_schema):
        """Return the OpenAPI cookie security scheme for the access token."""
        return {"type": "apiKey", "in": "cookie", "name": settings.AUTH_COOKIE_ACCESS}
