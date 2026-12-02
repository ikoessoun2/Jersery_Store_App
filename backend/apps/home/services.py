from rest_framework_simplejwt.tokens import RefreshToken


class LoginService:

    @staticmethod
    def login(user):
        refresh = RefreshToken.for_user(user)

        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }