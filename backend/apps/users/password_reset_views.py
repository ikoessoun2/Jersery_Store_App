"""HTTP endpoints for requesting and confirming password resets."""

import logging
from smtplib import SMTPException

from django.core.exceptions import ValidationError as DjangoValidationError
from django.urls import reverse
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.api import SessionDetailSerializer

from .serializer import (
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
)
from .password_reset_service import PasswordResetService


logger = logging.getLogger(__name__)


class PasswordResetRequestView(APIView):
    """Accept anonymous reset requests with a uniform acknowledgement."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Password Recovery"],
        summary="Request a password reset",
        description="Returns the same acknowledgement for any valid email address.",
        request=PasswordResetRequestSerializer,
        responses={
            202: SessionDetailSerializer,
            400: OpenApiResponse(description="The email field is missing or invalid."),
        },
    )
    def post(self, request):
        """Validate the email and attempt delivery without disclosing account state."""
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        confirm_url = request.build_absolute_uri(reverse("password_reset_confirm"))
        try:
            PasswordResetService.send_reset_email(
                serializer.validated_data["email"], confirm_url
            )
        except (SMTPException, OSError):
            # A transport failure must not change the public acknowledgement.
            logger.warning("Password reset email delivery failed.")

        return Response(
            {"detail": "If the account is eligible, a reset email will be sent."},
            status=status.HTTP_202_ACCEPTED,
        )


class PasswordResetConfirmView(APIView):
    """Exchange a valid reset link and a new password for a credential change."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Password Recovery"],
        summary="Confirm a password reset",
        request=PasswordResetConfirmSerializer,
        responses={
            200: SessionDetailSerializer,
            400: OpenApiResponse(description="Invalid, expired, or used link, or rejected password."),
        },
    )
    def post(self, request):
        """Validate the incoming fields and translate Django validation errors to HTTP 400."""
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            PasswordResetService.reset_password(**serializer.validated_data)
        except DjangoValidationError as exc:
            raise ValidationError({"detail": exc.messages}) from exc

        return Response({"detail": "Password reset successfully."})
