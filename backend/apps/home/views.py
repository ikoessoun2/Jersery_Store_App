from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import FileResponse, Http404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
import mimetypes

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed

from .serializers import LoginSerializer
from .services import LoginService


from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer


from rest_framework import status

from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()







DOCS_ROOT = (Path(settings.BASE_DIR) / "static" / "docs").resolve()

@api_view(["GET"])
@permission_classes([AllowAny])
def home(request):
    index_file = Path(settings.BASE_DIR) / "static" / "dist" / "index.html"
    return FileResponse(index_file.open("rb"), content_type="text/html")




@api_view(["GET"])
@permission_classes([AllowAny])
def official_docs(request, page="index.html"):
    file_path = (DOCS_ROOT / page).resolve()

    # Prevent directory traversal
    if not file_path.is_relative_to(DOCS_ROOT):
        raise Http404

    # Resolve directory URLs to their index.html
    if file_path.is_dir():
        file_path = file_path / "index.html"

    if not file_path.is_file():
        raise Http404

    content_type, _ = mimetypes.guess_type(file_path)

    return FileResponse(
        open(file_path, "rb"),
        content_type=content_type or "application/octet-stream",
    )




class TokenRefreshCookieView(APIView):
    """
    Refreshes an access token using the refresh token stored in an HTTP-only cookie.
    """

    authentication_classes = []
    permission_classes = []
    def post(self, request):
        """
        Validate the refresh token, check account status, and issue new tokens.

        Rejects refresh requests from inactive accounts.
        """

        refresh_token = request.COOKIES.get("refresh_token")

        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            # Validate the refresh token's signature and expiration.
            refresh = RefreshToken(refresh_token)

            # Retrieve the user associated with the refresh token.
            user_id = refresh[api_settings.USER_ID_CLAIM]

            user = User.objects.get(
                **{api_settings.USER_ID_FIELD: user_id}
            )

            # Reject tokens belonging to deactivated accounts.
            if not user.is_active:
                return Response(
                    {"detail": "User account is inactive."},
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            # Perform the normal Simple JWT refresh operation.
            serializer = TokenRefreshSerializer(
                data={"refresh": refresh_token}
            )

            serializer.is_valid(raise_exception=True)

        except InvalidToken:
            # The refresh token is invalid or its structure is not accepted.
            return Response(
                {"detail": "Invalid refresh token."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        except TokenError:
            # The token has expired, been blacklisted, or failed token validation.
            return Response(
                {"detail": "Refresh token has expired or is no longer valid."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        except User.DoesNotExist:
            # The token references a user who no longer exists.
            return Response(
                {"detail": "The user associated with this token does not exist."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        except KeyError:
            # The expected user ID claim is missing from the token.
            return Response(
                {"detail": "Refresh token is missing the required user identifier."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        except ValueError:
            # The user identifier has an invalid value or format.
            return Response(
                {"detail": "Refresh token contains an invalid user identifier."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        tokens = serializer.validated_data

        response = Response(
            {"detail": "Token refreshed successfully."},
            status=status.HTTP_200_OK,
        )

        # Issue the new access token as an HTTP-only cookie.
        response.set_cookie(
            key="access_token",
            value=tokens["access"],
            httponly=True,
            secure=not settings.DEBUG,
            samesite="Lax",
            path="/",
            max_age=int(api_settings.ACCESS_TOKEN_LIFETIME.total_seconds()),
        )

        # Replace the refresh cookie when token rotation is enabled.
        if "refresh" in tokens:
            response.set_cookie(
                key="refresh_token",
                value=tokens["refresh"],
                httponly=True,
                secure=not settings.DEBUG,
                samesite="Lax",
                path="/",
                max_age=int(api_settings.REFRESH_TOKEN_LIFETIME.total_seconds()),
            )

        return response
   
class LoginView(APIView):

    authentication_classes = []
    permission_classes = []

    def get_authenticate_header(self, request):
        return "Bearer"

    def post(self, request):

        serializer = LoginSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]

        tokens = LoginService.login(user)

        response = Response(
            {"detail": "Login successful."},
            status=status.HTTP_200_OK,
        )

        response.set_cookie(
            key="access_token",
            value=tokens["access"],
            max_age=int(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds()),
            httponly=True,
            secure=False,  # Set True in production with HTTPS
            samesite="Lax",
            path="/",
        )

        response.set_cookie(
            key="refresh_token",
            value=tokens["refresh"],
            max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
            httponly=True,
            secure=False,  # Set True in production with HTTPS
            samesite="Lax",
            path="/",
        )

        return response



class LogoutView(APIView):
    """
    Logs out a user by blacklisting their refresh token
    and clearing their authentication cookies.
    """

    authentication_classes = []
    permission_classes = []

    def post(self, request):
        """
        Validate and blacklist the refresh token, then instruct
        the browser to delete both authentication cookies.

        Returns:
            200 OK: Logout successful.
            401 Unauthorized: Refresh token is missing or invalid.
        """

        # Retrieve the refresh token from the HTTP-only cookie.
        refresh_token = request.COOKIES.get("refresh_token")

        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            # Validate the refresh token.
            refresh = RefreshToken(refresh_token)

            # Blacklist the refresh token to prevent future reuse.
            refresh.blacklist()

        except (InvalidToken, TokenError):
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Prepare a successful logout response.
        response = Response(
            {"detail": "Logout successful."},
            status=status.HTTP_200_OK,
        )

        # Delete the access-token cookie.
        response.delete_cookie(
            key="access_token",
            path="/",
            samesite="Lax",
        )

        # Delete the refresh-token cookie.
        response.delete_cookie(
            key="refresh_token",
            path="/",
            samesite="Lax",
        )

        return response
