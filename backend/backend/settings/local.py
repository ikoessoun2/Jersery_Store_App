"""Local development settings for the existing PostgreSQL and console-mail setup."""

import os

from .base import *  # noqa: F403


# Local security and browser origins
DEBUG = True
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "django-insecure-jersey-store-local-development-only-key")
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
CORS_ALLOWED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
CSRF_TRUSTED_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
CORS_ALLOW_CREDENTIALS = True
AUTH_COOKIE_SECURE = False
COMMUNICATION_WS_ORIGINS = [
    "http://localhost:8000", "http://127.0.0.1:8000", *CORS_ALLOWED_ORIGINS,
]
CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
if redis_url := os.environ.get("DJANGO_CHANNEL_REDIS_URL"):
    CHANNEL_LAYERS = {"default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer", "CONFIG": {"hosts": [redis_url]},
    }}


# Database
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "jersey_store"),
        "USER": os.environ.get("POSTGRES_USER", "jersey_store"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
        "HOST": os.environ.get("POSTGRES_HOST", "127.0.0.1"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}


# Static files and uploaded media
STATIC_URL = "/static/"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"  # noqa: F405


# Mail and local-only payment simulation
MAILERS = {"default": {"BACKEND": "django.core.mail.backends.console.EmailBackend"}}
CHECKOUT_MOCK_PAYMENTS_ENABLED = True

# Workstation-only overrides are excluded from Git.
try:
    from .local_overrides import *  # noqa: F403
except ModuleNotFoundError as exc:
    if exc.name != f"{__package__}.local_overrides":
        raise
