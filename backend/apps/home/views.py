"""Serve the frontend, handbook, and cookie-based session endpoints."""

import mimetypes
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.middleware.csrf import rotate_token
from django.http import FileResponse, Http404
from django.views.decorators.cache import never_cache
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken

from backend.api import SessionDetailSerializer

from .serializer import LoginSerializer
from .service import LoginService


User = get_user_model()
SESSION_REJECTED = OpenApiResponse(
    response=SessionDetailSerializer, description="Credentials or the refresh token were rejected.",
)
REFRESH_COOKIE = OpenApiParameter(
    "refresh_token", str, OpenApiParameter.COOKIE, required=True,
    description="The browser sends this HttpOnly cookie after sign-in.",
)
SESSION_COOKIES = OpenApiParameter(
    "Set-Cookie", str, OpenApiParameter.HEADER, response=[200],
    description="Issues, rotates, or expires the access and refresh cookies.",
)
REFRESH_COOKIES = OpenApiParameter(
    "Set-Cookie", str, OpenApiParameter.HEADER, response=[200, 401],
    description="Rotates the session cookies on success and expires both on rejection.",
)


DOCS_ROOT = (Path(settings.BASE_DIR) / "static" / "docs").resolve()
FRONTEND_DOCS_ROOT = (Path(settings.BASE_DIR) / "static" / "frontend-docs").resolve()

@extend_schema(exclude=True)
@never_cache
@api_view(["GET"])
@permission_classes([AllowAny])
def home(request):
    """Serve the entry file from the compiled frontend distribution."""
    index_file = Path(settings.BASE_DIR) / "static" / "dist" / "index.html"
    return FileResponse(index_file.open("rb"), content_type="text/html")


@extend_schema(exclude=True)
@api_view(["GET"])
@permission_classes([AllowAny])
@authentication_classes([])
def official_docs(request, page="index.html"):
    """Serve a built handbook page or asset from the allowed documentation directory."""
    return handbook_file(DOCS_ROOT, page)


@extend_schema(exclude=True)
@api_view(["GET"])
@permission_classes([AllowAny])
@authentication_classes([])
def frontend_docs(request, page="index.html"):
    """Serve the built admin workspace handbook under its own URL."""
    return handbook_file(FRONTEND_DOCS_ROOT, page)


def handbook_file(root, page):
    """Serve a page or asset only if the resolved path is inside the selected handbook."""
    file_path = (root / page).resolve()

    # Prevent directory traversal
    if not file_path.is_relative_to(root):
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


def set_session_cookies(response, tokens):
    """Write the access cookie and replace the refresh cookie when one is issued."""
    policy = {
        "httponly": settings.AUTH_COOKIE_HTTP_ONLY,
        "secure": settings.AUTH_COOKIE_SECURE,
        "samesite": settings.AUTH_COOKIE_SAMESITE,
    }
    response.set_cookie(
        key=settings.AUTH_COOKIE_ACCESS, value=tokens["access"], path="/",
        max_age=int(api_settings.ACCESS_TOKEN_LIFETIME.total_seconds()),
        **policy,
    )
    if "refresh" in tokens:
        response.set_cookie(
            key=settings.AUTH_COOKIE_REFRESH, value=tokens["refresh"],
            path=settings.AUTH_COOKIE_REFRESH_PATH,
            max_age=int(api_settings.REFRESH_TOKEN_LIFETIME.total_seconds()),
            **policy,
        )


def clear_session_cookies(response):
    """Expire both JWT cookies using the same paths used when issuing them."""
    response.delete_cookie(
        settings.AUTH_COOKIE_ACCESS, path="/", samesite=settings.AUTH_COOKIE_SAMESITE,
    )
    response.delete_cookie(
        settings.AUTH_COOKIE_REFRESH, path=settings.AUTH_COOKIE_REFRESH_PATH,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )
    return response


def reject_refresh(detail):
    """End the browser session after a refresh token fails validation."""
    return clear_session_cookies(Response(
        {"detail": detail}, status=status.HTTP_401_UNAUTHORIZED,
    ))


class TokenRefreshCookieView(APIView):
    """
    Refreshes an access token using the refresh token stored in an HTTP-only cookie.
    """

    authentication_classes = []
    permission_classes = []
    @extend_schema(
        tags=["Authentication"], summary="Refresh your session",
        request=None, parameters=[REFRESH_COOKIE, REFRESH_COOKIES],
        responses={200: SessionDetailSerializer, 401: SESSION_REJECTED},
    )
    def post(self, request):
        """
        Validate the refresh token, check account status, and issue new tokens.

        Rejects refresh requests from inactive accounts.
        """

        refresh_token = request.COOKIES.get(settings.AUTH_COOKIE_REFRESH)

        if not refresh_token:
            return reject_refresh("Refresh token is required.")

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
                return reject_refresh("User account is inactive.")

            # Perform the normal Simple JWT refresh operation.
            serializer = TokenRefreshSerializer(
                data={"refresh": refresh_token}
            )

            serializer.is_valid(raise_exception=True)

        except (InvalidToken, AuthenticationFailed):
            # The refresh token is invalid or its structure is not accepted.
            return reject_refresh("Invalid refresh token.")

        except TokenError:
            # The token has expired, been blacklisted, or failed token validation.
            return reject_refresh("Refresh token has expired or is no longer valid.")

        except User.DoesNotExist:
            # The token references a user who no longer exists.
            return reject_refresh("The user associated with this token does not exist.")

        except KeyError:
            # The expected user ID claim is missing from the token.
            return reject_refresh("Refresh token is missing the required user identifier.")

        except (TypeError, ValueError):
            # The user identifier has an invalid value or format.
            return reject_refresh("Refresh token contains an invalid user identifier.")

        tokens = serializer.validated_data

        response = Response(
            {"detail": "Token refreshed successfully."},
            status=status.HTTP_200_OK,
        )

        set_session_cookies(response, tokens)
        return response

class LoginView(APIView):
    """Issue session cookies after verifying an account password."""

    authentication_classes = []
    permission_classes = []

    def get_authenticate_header(self, request):
        """Keep invalid login credentials as HTTP 401."""
        return "Bearer"

    @extend_schema(
        tags=["Authentication"], summary="Sign in",
        request=LoginSerializer, parameters=[SESSION_COOKIES],
        responses={
            200: SessionDetailSerializer,
            400: OpenApiResponse(description="The submitted email or password is invalid."),
            401: SESSION_REJECTED,
        },
    )
    def post(self, request):
        """Issue cookie tokens for an active, verified account with valid credentials."""
        serializer = LoginSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]

        tokens = LoginService.login(user)
        rotate_token(request)

        response = Response(
            {"detail": "Login successful."},
            status=status.HTTP_200_OK,
        )

        set_session_cookies(response, tokens)
        return response


class LogoutView(APIView):
    """
    Logs out a user by blacklisting their refresh token
    and clearing their authentication cookies.
    """

    authentication_classes = []
    permission_classes = []

    @extend_schema(
        tags=["Authentication"], summary="Sign out",
        request=None, parameters=[REFRESH_COOKIE, SESSION_COOKIES],
        responses={200: SessionDetailSerializer, 401: SESSION_REJECTED},
    )
    def post(self, request):
        """
        Validate and blacklist the refresh token, then instruct
        the browser to delete both authentication cookies.

        Returns:
            200 OK: Logout successful.
            401 Unauthorized: Refresh token is missing or invalid.
        """

        # Retrieve the refresh token from the HTTP-only cookie.
        refresh_token = request.COOKIES.get(settings.AUTH_COOKIE_REFRESH)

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

        return clear_session_cookies(response)
