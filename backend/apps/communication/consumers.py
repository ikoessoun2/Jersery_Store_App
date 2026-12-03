"""Deliver scoped inbox change hints over a cookie-authenticated WebSocket."""

import asyncio
import time
from types import SimpleNamespace

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.conf import settings
from rest_framework.exceptions import AuthenticationFailed

from apps.home.authentication import CookieJWTAuthentication

from .identity import GUEST_COOKIE, account_key, guest_key, resolve_guest


@database_sync_to_async
def socket_identity(cookies):
    """Return a group and expiry using the HTTP JWT rules or an unexpired guest cookie."""
    if settings.AUTH_COOKIE_ACCESS in cookies:
        try:
            user, token = CookieJWTAuthentication().authenticate(SimpleNamespace(COOKIES=cookies))
        except AuthenticationFailed:
            return None
        return account_key(user), token["exp"], user.role
    guest = resolve_guest(cookies.get(GUEST_COOKIE))
    if guest:
        return guest_key(guest), guest.expires_at.timestamp(), None
    return None


class InboxConsumer(AsyncJsonWebsocketConsumer):
    """Hold one receive-only subscription to a server-selected inbox."""

    group = None
    expiry_task = None

    async def connect(self):
        """Authenticate before joining an inbox or accepting the handshake."""
        self.identity = await socket_identity(self.scope["cookies"])
        if self.identity is None:
            await self.close(code=4401)
            return
        group, expires, _ = self.identity
        await self.channel_layer.group_add(group, self.channel_name)
        self.group = group
        await self.accept()
        self.expiry_task = asyncio.create_task(self.close_on_expiry(expires))

    async def close_on_expiry(self, expires):
        """Close an idle socket when its access credential expires."""
        await asyncio.sleep(max(0, expires - time.time()))
        await self.close(code=4401)

    async def disconnect(self, close_code):
        """Clean up group membership and cancel the connection's expiry timer."""
        if self.expiry_task:
            self.expiry_task.cancel()
        if self.group:
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        """Reject client commands. All writes go through the authenticated HTTP API."""
        await self.close(code=4405)

    async def inbox_update(self, event):
        """Recheck current access before delivering a hint to a long-lived connection."""
        if await socket_identity(self.scope["cookies"]) != self.identity:
            await self.close(code=4401)
            return
        await self.send_json(event["payload"])
