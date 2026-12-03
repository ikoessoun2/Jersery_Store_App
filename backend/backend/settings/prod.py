"""Production settings supplied by the deployment environment."""

import os

from .base import *  # noqa: F403


def environment_list(name, *, required=False):
    """Return a comma-separated setting with spaces and empty entries removed."""
    value = os.environ[name] if required else os.environ.get(name, "")
    entries = [entry.strip() for entry in value.split(",") if entry.strip()]
    if required and not entries:
        raise ValueError(f"{name} must include at least one value.")
    return entries


# Deployment security and browser origins
DEBUG = False
SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
ALLOWED_HOSTS = environment_list("DJANGO_ALLOWED_HOSTS", required=True)
CORS_ALLOWED_ORIGINS = environment_list("DJANGO_CORS_ALLOWED_ORIGINS")
CSRF_TRUSTED_ORIGINS = environment_list("DJANGO_CSRF_TRUSTED_ORIGINS")
CORS_ALLOW_CREDENTIALS = bool(CORS_ALLOWED_ORIGINS)
CUSTOMER_EMAIL_VERIFICATION_URL = os.environ.get("DJANGO_CUSTOMER_EMAIL_VERIFICATION_URL", "")
COMMUNICATION_WS_ORIGINS = [*CSRF_TRUSTED_ORIGINS, *environment_list("DJANGO_WEBSOCKET_ORIGINS")]
CHANNEL_LAYERS = {"default": {
    "BACKEND": "channels_redis.core.RedisChannelLayer",
    "CONFIG": {"hosts": [os.environ.get("DJANGO_CHANNEL_REDIS_URL", "redis://127.0.0.1:6379/0")]},
}}
AUTH_COOKIE_SECURE = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
# Use "None" only for a deliberately cross-site HTTPS frontend with explicit origin lists.
AUTH_COOKIE_SAMESITE = os.environ.get("DJANGO_API_COOKIE_SAMESITE", "Lax")
CSRF_COOKIE_SAMESITE = AUTH_COOKIE_SAMESITE
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False


# PostgreSQL connection supplied by the deployment
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["POSTGRES_DB"],
        "USER": os.environ["POSTGRES_USER"],
        "PASSWORD": os.environ["POSTGRES_PASSWORD"],
        "HOST": os.environ["POSTGRES_HOST"],
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        "OPTIONS": {"sslmode": os.environ.get("POSTGRES_SSLMODE", "require")},
    }
}


# Collected assets and uploaded media
STATIC_URL = os.environ.get("DJANGO_STATIC_URL", "/static/")
STATIC_ROOT = os.environ.get("DJANGO_STATIC_ROOT", BASE_DIR / "staticfiles")  # noqa: F405
MEDIA_URL = os.environ.get("DJANGO_MEDIA_URL", "/media/")
MEDIA_ROOT = os.environ.get("DJANGO_MEDIA_ROOT", BASE_DIR / "media")  # noqa: F405


# Mail delivery and payment mode
DEFAULT_FROM_EMAIL = os.environ["DJANGO_DEFAULT_FROM_EMAIL"]
MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {
            "host": os.environ["DJANGO_EMAIL_HOST"],
            "port": int(os.environ.get("DJANGO_EMAIL_PORT", "587")),
            "username": os.environ.get("DJANGO_EMAIL_USERNAME", ""),
            "password": os.environ.get("DJANGO_EMAIL_PASSWORD", ""),
            "use_tls": True,
            "timeout": 10,
        },
    },
}
CHECKOUT_MOCK_PAYMENTS_ENABLED = False
