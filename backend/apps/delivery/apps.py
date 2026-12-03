"""Register the delivery app before fulfillment contracts are defined."""

from django.apps import AppConfig


class DeliveryConfig(AppConfig):
    """Provide an app boundary for future shipping and pickup work."""

    name = "apps.delivery"
