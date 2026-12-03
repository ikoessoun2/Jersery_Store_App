"""Seed one Django superuser without exposing a password in shell arguments."""

from getpass import GetPassWarning, getpass
from warnings import catch_warnings, simplefilter

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError

from apps.users.exceptions import InvalidUserData
from apps.users.service import UserService


class Command(BaseCommand):
    """Create a bootstrap administrator and safely handle repeat invocations."""

    help = "Seed an initial superuser for Django admin. Prompts privately for a password."
    requires_migrations_checks = True

    def add_arguments(self, parser):
        """Accept the required account identity as non-secret CLI arguments."""
        parser.add_argument("--email", required=True)
        parser.add_argument("--first-name", required=True)
        parser.add_argument("--last-name", required=True)
        parser.add_argument("--phone-number", required=True)

    def handle(self, *args, **options):
        """Validate the identity, prompt for credentials, and create the account once."""
        user_model = get_user_model()
        email = user_model.objects.normalize_email(options["email"].strip())
        existing = user_model.objects.filter(email__iexact=email).first()
        if existing is not None:
            if existing.is_active and existing.is_staff and existing.is_superuser and (
                existing.role == user_model.Role.ADMINISTRATOR
            ):
                self.stdout.write("The administrator already exists. No changes made.")
                return
            raise CommandError("An existing account uses this email. Its privileges were not changed.")

        user = user_model(
            email=email,
            first_name=options["first_name"].strip(),
            last_name=options["last_name"].strip(),
            phone_number=options["phone_number"].strip(),
            role=user_model.Role.ADMINISTRATOR,
            is_staff=True,
            is_superuser=True,
        )
        if not user.first_name or not user.last_name:
            raise CommandError("Enter both a first and a last name.")

        try:
            UserService().validate_phone_number(user.phone_number)
            user.full_clean(exclude=["password"])
        except (InvalidUserData, ValidationError) as exc:
            raise CommandError(str(exc)) from exc

        password = self.read_password()
        try:
            validate_password(password, user)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc

        try:
            user_model.objects.create_superuser(
                email=user.email, password=password, first_name=user.first_name,
                last_name=user.last_name, phone_number=user.phone_number,
            )
        except IntegrityError as exc:
            # The database has the final say if another operator seeds concurrently.
            raise CommandError("An account already uses this email or phone number.") from exc
        self.stdout.write(self.style.SUCCESS("Superuser created. Sign in at /admin/."))

    @staticmethod
    def read_password():
        """Prompt twice without echo and reject mismatched or unavailable input."""
        try:
            with catch_warnings():
                simplefilter("error", GetPassWarning)
                password = getpass("New superuser password: ")
                confirmation = getpass("Confirm password: ")
        except (GetPassWarning, EOFError, KeyboardInterrupt) as exc:
            raise CommandError("Run this command from an interactive terminal with private input.") from exc
        if not password or password != confirmation:
            raise CommandError("Passwords must be nonempty and match.")
        return password
