"""Expose the email verification request and confirmation endpoints."""

import logging
from smtplib import SMTPException

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.urls import reverse
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .email_verification_service import EmailVerificationService
from backend.api import SessionDetailSerializer

from .serializer import (
    EmailVerificationConfirmSerializer,
    EmailVerificationRequestSerializer,
)


logger = logging.getLogger(__name__)


class EmailVerificationRequestView(APIView):
    """Accept anonymous verification requests with a uniform acknowledgement."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Email Verification"],
        summary="Request an email verification message",
        request=EmailVerificationRequestSerializer,
        responses={
            202: SessionDetailSerializer,
            400: OpenApiResponse(description="The email field is missing or invalid."),
        },
    )
    def post(self, request):
        """Validate the input and attempt delivery without returning account state."""
        serializer = EmailVerificationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        confirm_url = settings.CUSTOMER_EMAIL_VERIFICATION_URL or request.build_absolute_uri(
            reverse("users:email-verification-confirm"),
        )
        try:
            EmailVerificationService.send_verification_email(
                serializer.validated_data["email"], confirm_url,
            )
        except (SMTPException, OSError):
            # Keep the same response when delivery fails for an eligible account.
            logger.warning("Email verification delivery failed.")

        return Response(
            {"detail": "If the account is eligible, a verification email will be sent."},
            status=status.HTTP_202_ACCEPTED,
        )


class EmailVerificationConfirmView(APIView):
    """Verify an address using the account identifier and token from the email."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Email Verification"],
        summary="Confirm an email address",
        request=EmailVerificationConfirmSerializer,
        responses={
            200: SessionDetailSerializer,
            400: OpenApiResponse(description="The verification link is invalid, expired, or used."),
        },
    )
    def post(self, request):
        """Redeem the token and return confirmation without issuing session cookies."""
        serializer = EmailVerificationConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            EmailVerificationService.verify(**serializer.validated_data)
        except DjangoValidationError as exc:
            raise ValidationError({"detail": exc.messages}) from exc

        return Response({"detail": "Email address verified."})
