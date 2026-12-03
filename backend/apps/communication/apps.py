"""Register communication subscribers at Django startup."""

from django.apps import AppConfig


class CommunicationConfig(AppConfig):
    """Connect the communication app to domain events."""

    name = "apps.communication"

    def ready(self):
        """Register subscribers after all models are loaded."""
        from . import subscribers  # noqa: F401
