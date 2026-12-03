"""
ASGI config for backend project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings.local')

django_application = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import OriginValidator
from channels.sessions import CookieMiddleware
from django.conf import settings
from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler
from django.urls import path

from apps.communication.consumers import InboxConsumer


application = ProtocolTypeRouter({
    "http": ASGIStaticFilesHandler(django_application) if settings.DEBUG else django_application,
    "websocket": OriginValidator(
        CookieMiddleware(URLRouter([path("ws/communication/", InboxConsumer.as_asgi())])),
        settings.COMMUNICATION_WS_ORIGINS,
    ),
})
