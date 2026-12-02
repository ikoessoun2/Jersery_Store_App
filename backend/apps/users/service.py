"""Apply account validation before persisting administrative changes."""

import re

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .exceptions import InvalidUserData
from .repository import UserRepository


class UserService:
    """Coordinate account creation and updates with the user repository."""

    def __init__(self):
        """Use the repository backed by the project's custom user model."""
        self.repository = UserRepository()

    def validate_password(self, password):
        """Return the password after Django validation or raise InvalidUserData."""
        try:
            validate_password(password)
        except ValidationError as exc:
            raise InvalidUserData("; ".join(exc.messages)) from exc
        return password

    def validate_phone_number(self, phone_number):
        """Require a plus sign followed by digits for service-level callers."""
        if not re.fullmatch(r"\+[0-9]+", phone_number):
            raise InvalidUserData("Phone number must start with '+' followed by digits only.")

    def create_admin(self, email, password, first_name, last_name, phone_number):
        """Validate required details and create an administrator with a hashed password.

        Invalid details raise InvalidUserData. Duplicate details and database
        failures are translated by the repository.
        """
        self.validate_phone_number(phone_number)
        self.validate_password(password)
        for field, value in {
            "email": email, "first_name": first_name, "last_name": last_name,
        }.items():
            if not value or not value.strip():
                raise InvalidUserData(f"{field.replace('_', ' ').title()} is required.")

        return self.repository.create_admin(
            email=email, password=password, first_name=first_name,
            last_name=last_name, phone_number=phone_number,
        )

    def create_customer(self, email, password, first_name, last_name, phone_number):
        """Validate credentials and return a newly persisted customer without staff privileges."""
        self.validate_phone_number(phone_number)
        self.validate_password(password)
        return self.repository.create_customer(
            email=email, password=password, first_name=first_name,
            last_name=last_name, phone_number=phone_number,
        )

    def update_account(self, account, changes):
        """Persist validated contact or activation fields on the selected account.

        The view supplies only writable fields from its update serializer.
        Duplicate contact values raise UserAlreadyExists.
        """
        self.repository.update_account(account, changes)

    def update_admin(self, user_id, **kwargs):
        """Apply the existing service-level validation for direct administrator updates."""
        if "phone_number" in kwargs:
            self.validate_phone_number(kwargs["phone_number"])
        if "password" in kwargs:
            self.validate_password(kwargs["password"])
        return self.repository.update_user(user_id, **kwargs)