"""Send and redeem email-ownership tokens for user accounts."""

from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from .models import User


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    """Use Django's token lifetime with an independent signing purpose."""

    key_salt = "apps.users.email_verification"

    def _make_hash_value(self, user, timestamp):
        """Bind the token to the email and invalidate it once verification succeeds."""
        return f"{super()._make_hash_value(user, timestamp)}:{user.email_is_verified}"


verification_tokens = EmailVerificationTokenGenerator()


class EmailVerificationService:
    """Use the configured mailer to prove ownership of an account's address."""

    @staticmethod
    def send_verification_email(email, confirm_url):
        """Send a link to an active, unverified account, if one exists."""
        account = User.objects.filter(
            email=User.objects.normalize_email(email), is_active=True, email_is_verified=False,
        ).first()
        if account is None:
            return

        query = urlencode({
            "uid": urlsafe_base64_encode(force_bytes(account.pk)),
            "token": verification_tokens.make_token(account),
        })
        send_mail(
            "Verify your Jersey Store email address",
            "Use the values in this link to confirm your Jersey Store email address:\n\n"
            f"{confirm_url}?{query}\n\n"
            "If you did not request this message, you can ignore it.",
            settings.DEFAULT_FROM_EMAIL,
            [account.email],
        )

    @staticmethod
    @transaction.atomic
    def verify(uid, token):
        """Confirm the address or raise ValidationError for a rejected token.

        Lock the user until the flag is committed so competing confirmations
        cannot both redeem the same token.
        """
        try:
            account_id = User._meta.pk.to_python(urlsafe_base64_decode(uid).decode())
            account = User.objects.select_for_update().get(
                pk=account_id, is_active=True, email_is_verified=False,
            )
        except (ValueError, OverflowError, ValidationError, User.DoesNotExist):
            raise ValidationError("Invalid or expired email verification link.") from None

        if not verification_tokens.check_token(account, token):
            raise ValidationError("Invalid or expired email verification link.")

        account.email_is_verified = True
        account.save(update_fields=["email_is_verified"])