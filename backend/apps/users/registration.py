"""Register shoppers through a public endpoint with the existing email verification flow."""

import logging
from smtplib import SMTPException

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from backend.api import SessionDetailSerializer

from .email_verification_service import EmailVerificationService
from .exceptions import InvalidUserData, UserAlreadyExists
from .serializer import AccountCreateSerializer
from .service import UserService


logger = logging.getLogger(__name__)


def deliver_registration_email(email, confirmation_url):
    """Attempt mail after commit. The shopper can use the resend endpoint on failure."""
    try:
        EmailVerificationService.send_verification_email(email, confirmation_url)
    except (SMTPException, OSError):
        logger.warning("Customer registration verification delivery failed.")


class RegistrationView(APIView):
    """Accept public customer signup using the same validation as staff-created accounts."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "customer_registration"

    @extend_schema(
        tags=["Customer Accounts"], summary="Register a customer account",
        request=AccountCreateSerializer,
        responses={
            202: SessionDetailSerializer,
            400: OpenApiResponse(description="Invalid contact details or password."),
            429: OpenApiResponse(description="Registration rate limit reached."),
        },
    )
    def post(self, request):
        """Create an unverified non-staff account and return the same response for duplicates."""
        serializer = AccountCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            customer = UserService().create_customer(**serializer.validated_data)
        except InvalidUserData as exc:
            raise ValidationError({"detail": str(exc)}) from exc
        except UserAlreadyExists:
            # Keep the same acknowledgement for duplicate email or phone values.
            pass
        else:
            destination = settings.CUSTOMER_EMAIL_VERIFICATION_URL or request.build_absolute_uri(
                reverse("users:email-verification-confirm"),
            )
            transaction.on_commit(lambda: deliver_registration_email(customer.email, destination))
        return Response({"detail": "If registration is available, check your email to verify your account."}, status=202)
