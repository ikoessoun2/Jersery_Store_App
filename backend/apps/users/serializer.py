"""Validate account writes and serialize account data without credentials."""

from rest_framework import serializers

from .models import User


class AccountSerializer(serializers.ModelSerializer):
    """Expose persisted contact details, role, and activation state."""

    class Meta:
        model = User
        fields = (
            "id", "email", "first_name", "last_name", "phone_number", "role", "is_active", "email_is_verified",
        )
        read_only_fields = fields


class AccountContactSerializer(serializers.ModelSerializer):
    """Validate contact fields shared by account creation and updates.

    Uniqueness is enforced by PostgreSQL so concurrent writes produce the
    same conflict response as a duplicate detected in a single request.
    """

    phone_number = serializers.RegexField(r"^\+[0-9]+\Z", max_length=20)

    class Meta:
        model = User
        fields = ("email", "first_name", "last_name", "phone_number")
        extra_kwargs = {
            "email": {"validators": []},
            "first_name": {"required": True, "allow_blank": False},
            "last_name": {"required": True, "allow_blank": False},
        }


class AccountCreateSerializer(AccountContactSerializer):
    """Require a password for creation while the view determines the role."""

    password = serializers.CharField(write_only=True, trim_whitespace=False)

    class Meta(AccountContactSerializer.Meta):
        fields = (*AccountContactSerializer.Meta.fields, "password")


class AccountUpdateSerializer(AccountContactSerializer):
    """Allow PATCH of contact details and activation state on an existing account."""

    is_active = serializers.BooleanField(required=False)

    class Meta(AccountContactSerializer.Meta):
        fields = (*AccountContactSerializer.Meta.fields, "is_active")

    def validate_email(self, email):
        """Normalize the email domain consistently with account creation."""
        return User.objects.normalize_email(email)


class PasswordResetRequestSerializer(serializers.Serializer):
    """Accept an email address without exposing whether an account owns it."""

    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Accept the identifier and token from the email and a replacement password."""

    uid = serializers.CharField(max_length=128)
    token = serializers.CharField(max_length=128)
    new_password = serializers.CharField(
        write_only=True, trim_whitespace=False, max_length=4096
    )



class EmailVerificationRequestSerializer(serializers.Serializer):
    """Accept the email address to verify."""

    email = serializers.EmailField()


class EmailVerificationConfirmSerializer(serializers.Serializer):
    """Validate the shape of the identifier and token delivered by email."""

    uid = serializers.CharField(max_length=128)
    token = serializers.CharField(max_length=128)