"""Deliver and redeem password reset tokens for user accounts."""

from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode


class PasswordResetService:
    """Deliver and redeem Django's time-limited, password-bound reset tokens."""

    @staticmethod
    def send_reset_email(email, confirm_url):
        """Send a reset link for an active account with a usable password.

        Return without sending when the email is unknown or the account is
        ineligible. The view returns the same acknowledgement in either case.
        """
        user_model = get_user_model()
        account = user_model.objects.filter(
            email=user_model.objects.normalize_email(email), is_active=True
        ).first()
        if account is None or not account.has_usable_password():
            return

        query = urlencode({
            "uid": urlsafe_base64_encode(force_bytes(account.pk)),
            "token": default_token_generator.make_token(account),
        })
        send_mail(
            "Reset your Jersey Store password",
            "Use this link with the password reset confirmation endpoint:\n\n"
            f"{confirm_url}?{query}\n\n"
            "If you did not request a password reset, you can ignore this email.",
            settings.DEFAULT_FROM_EMAIL,
            [account.email],
        )

    @staticmethod
    @transaction.atomic
    def reset_password(uid, token, new_password):
        """Validate the token and password, then save a new password hash.

        Invalid, expired, or consumed tokens raise Django ValidationError.
        A row lock makes concurrent submissions check the latest password
        hash before redeeming the token.
        """
        user_model = get_user_model()
        try:
            account_id = user_model._meta.pk.to_python(
                urlsafe_base64_decode(uid).decode()
            )
            account = user_model.objects.select_for_update().get(
                pk=account_id, is_active=True
            )
        except (ValueError, OverflowError, ValidationError, user_model.DoesNotExist):
            raise ValidationError("Invalid or expired password reset link.") from None

        if not account.has_usable_password() or not default_token_generator.check_token(account, token):
            raise ValidationError("Invalid or expired password reset link.")

        validate_password(new_password, account)
        account.set_password(new_password)
        account.save(update_fields=["password"])
