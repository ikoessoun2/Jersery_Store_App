"""Validate checkout start keys and local simulator outcome choices."""

from rest_framework import serializers

from apps.payments.models import Payment


class CheckoutStartSerializer(serializers.Serializer):
    """Require a client key so starting checkout is safe to retry."""

    idempotency_key = serializers.UUIDField()


class MockPaymentOutcomeSerializer(serializers.Serializer):
    """Accept only the simulated outcome, without payment credentials."""

    outcome = serializers.ChoiceField(choices=Payment.Outcome.choices)
