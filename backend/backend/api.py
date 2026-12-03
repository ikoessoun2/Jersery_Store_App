"""Common response schemas shared by otherwise independent API modules."""

from drf_spectacular.utils import OpenApiResponse
from rest_framework import serializers


class SessionDetailSerializer(serializers.Serializer):
    """Describe a single authentication or account-recovery message."""

    detail = serializers.CharField()


CUSTOMER_ERRORS = {
    401: OpenApiResponse(description="Sign in with a valid access cookie."),
    403: OpenApiResponse(description="This operation requires a customer account."),
}
OWNED_RECORD_NOT_FOUND = OpenApiResponse(
    description="No accessible record matches the requested identifier.",
)
