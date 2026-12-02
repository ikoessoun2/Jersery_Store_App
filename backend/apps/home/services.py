"""Issue session tokens for authenticated users."""

from rest_framework_simplejwt.tokens import RefreshToken


class LoginService:
    """Issue a token pair after the caller verifies the account's credentials."""

    @staticmethod
    def login(user):
        """Return serialized access and refresh JWTs for the authenticated user."""
        refresh = RefreshToken.for_user(user)

        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }
