"""Persist conversations, recipient inboxes, and pending stock publications."""

import uuid

from django.conf import settings
from django.db import models


class Guest(models.Model):
    """Identify a browser by a stored digest of its expiring support cookie."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    digest = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()


class Conversation(models.Model):
    """Represent one support thread per identity or one thread per administrator pair."""

    class Kind(models.TextChoices):
        SUPPORT = "support", "Support"
        DIRECT = "direct", "Private chat"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=8, choices=Kind.choices)
    identity_key = models.CharField(max_length=100, unique=True)
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.CASCADE)
    guest = models.ForeignKey(Guest, null=True, on_delete=models.PROTECT)
    participants = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name="private_conversations")
    updated_at = models.DateTimeField(auto_now=True, db_index=True)


class Message(models.Model):
    """Store plain text and the client key used to safely retry a send."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    sender_key = models.CharField(max_length=64)
    sender_name = models.CharField(max_length=254)
    client_id = models.UUIDField()
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("conversation", "sender_key", "client_id"), name="unique_communication_send",
            ),
        ]
        indexes = [models.Index(fields=("conversation", "-created_at", "-id"))]


class Notification(models.Model):
    """Record a durable update and independent read state for one recipient."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient_key = models.CharField(max_length=64)
    event_key = models.CharField(max_length=128)
    kind = models.CharField(max_length=48)
    title = models.CharField(max_length=160)
    data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("recipient_key", "event_key"), name="unique_communication_notice"),
        ]
        indexes = [
            models.Index(fields=("recipient_key", "-created_at", "-id")),
            models.Index(fields=("recipient_key", "read_at")),
        ]


class PendingStockEvent(models.Model):
    """Snapshot a committed stock transition for retryable inbox publication."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    variant_id = models.PositiveBigIntegerField()
    sku = models.CharField(max_length=255)
    available = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
