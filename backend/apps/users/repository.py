"""Persist account writes and translate database uniqueness conflicts."""

from django.db import DatabaseError, IntegrityError, transaction

from .exceptions import UserAlreadyExists, UserCreationError
from .models import User


class UserRepository:
    """Write accounts through the custom manager and persist targeted updates."""

    def create_admin(self, **details):
        """Create a superuser with the administrator role and a hashed password."""
        return self._create(User.objects.create_superuser, User.Role.ADMINISTRATOR, details)

    def create_customer(self, **details):
        """Create a customer with a hashed password and default non-staff privileges."""
        return self._create(User.objects.create_user, User.Role.CUSTOMER, details)

    def _create(self, create_user, role, details):
        """Insert an account and translate PostgreSQL unique constraint violations.

        The atomic block rolls back the failed insert before its exception is
        mapped, keeping any enclosing transaction usable.
        """
        try:
            with transaction.atomic():
                return create_user(role=role, **details)
        except IntegrityError as exc:
            if getattr(exc.__cause__, "sqlstate", None) == "23505":
                raise UserAlreadyExists("An account already uses this email or phone number.") from exc
            raise UserCreationError("Unable to create account.") from exc
        except DatabaseError as exc:
            raise UserCreationError("Unable to create account.") from exc

    def update_account(self, account, changes):
        """Save the submitted fields together or raise UserAlreadyExists on conflict."""
        for field, value in changes.items():
            setattr(account, field, value)

        try:
            with transaction.atomic():
                # Targeted writes preserve fields changed by another request.
                account.save(update_fields=changes.keys())
        except IntegrityError as exc:
            if getattr(exc.__cause__, "sqlstate", None) == "23505":
                raise UserAlreadyExists("An account already uses this email or phone number.") from exc
            raise

    def update_user(self, user_id, **kwargs):
        """Update an account by ID for existing service-level callers.

        A supplied password is hashed before persistence.
        """
        try:
            account = User.objects.get(pk=user_id)
        except User.DoesNotExist as exc:
            raise UserCreationError("User not found.") from exc

        if "password" in kwargs:
            account.set_password(kwargs["password"])
            kwargs["password"] = account.password
        self.update_account(account, kwargs)
        return account