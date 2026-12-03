"""Resolve account and guest identities consistently across HTTP and WebSockets."""

import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Guest


GUEST_COOKIE = "store_support"
GUEST_AGE = timedelta(days=30)
User = get_user_model()


def account_key(user):
    """Return the server-assigned inbox identifier for a signed-in account."""
    return f"user.{user.pk}"


def guest_key(guest):
    """Return the inbox identifier for a verified guest cookie."""
    return f"guest.{guest.pk}"


def active_admins():
    """Return accounts eligible to receive support and stock notifications."""
    return User.objects.filter(is_active=True, role=User.Role.ADMINISTRATOR)


def resolve_guest(token):
    """Find the live guest matching a cookie without storing the credential itself."""
    if not token or len(token) != 43:
        return None
    digest = hashlib.sha256(token.encode()).hexdigest()
    return Guest.objects.filter(digest=digest, expires_at__gt=timezone.now()).first()


def new_guest():
    """Create an independent random credential and persist its digest and expiry."""
    token = secrets.token_urlsafe(32)
    guest = Guest.objects.create(
        digest=hashlib.sha256(token.encode()).hexdigest(), expires_at=timezone.now() + GUEST_AGE,
    )
    return guest, token


def issue_guest_cookie(response, token):
    """Apply the API's deployment cookie policy to the support credential."""
    response.set_cookie(
        GUEST_COOKIE, token, max_age=int(GUEST_AGE.total_seconds()), httponly=True,
        secure=settings.AUTH_COOKIE_SECURE, samesite=settings.AUTH_COOKIE_SAMESITE,
    )
