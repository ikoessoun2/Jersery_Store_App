
"""Define user identity and application roles for the Jersey Store."""

from django.contrib.auth.models import AbstractUser
from django.db import models

from .managers import CustomUserManager


class User(AbstractUser):
    """Authenticate by email and track verification and activation separately."""

    class Role(models.TextChoices):
        """Define application roles independently of Django staff permissions."""
        CUSTOMER = "CUSTOMER", "Customer"
        ADMINISTRATOR = "ADMINISTRATOR", "Administrator"


    username = None
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, unique=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CUSTOMER
    )
    email_is_verified = models.BooleanField(default=False)
    objects = CustomUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name", "phone_number"]
