"""Validate the credentials accepted by the session endpoint."""

from django.contrib.auth import authenticate
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed


class LoginSerializer(serializers.Serializer):
    """Authenticate active accounts with verified email addresses."""

    email = serializers.EmailField(
        trim_whitespace=True,
    )
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate(self, attrs):
        """Resolve the account and attach it for session-token issuance."""
        email = attrs.get("email")
        password = attrs.get("password")

        user = authenticate(
            request=self.context.get("request"),
            email=email,
            password=password,
        )

        if user is None:
            raise AuthenticationFailed("Invalid email or password.")

        if not user.is_active:
            raise serializers.ValidationError(
                {"detail": "This account is inactive."}
            )

        if not user.email_is_verified:
            raise AuthenticationFailed("Invalid email or password.")

        attrs["user"] = user

        return attrs
