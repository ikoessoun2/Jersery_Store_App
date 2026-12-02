
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken


class CookieJWTAuthentication(JWTAuthentication):
    """
    Authenticate requests using an access token stored in an HttpOnly cookie.
    """

    def authenticate(self, request):
        access_token = request.COOKIES.get("access_token")

        if not access_token:
            return None

        validated_token = self.get_validated_token(
            access_token.encode("utf-8")
        )

        return self.get_user(validated_token), validated_token

    def authenticate_header(self, request):
        return "Bearer"
