"""Own conversation access, atomic sends, recipient selection, and live updates."""

import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.db.models import Q
from rest_framework.exceptions import APIException, NotFound

from .identity import User, account_key, active_admins, guest_key
from .models import Conversation, Message, Notification


logger = logging.getLogger(__name__)


class MessageConflict(APIException):
    """Reject a send identifier reused with different message content."""

    status_code = 409


def visible_conversations(user, guest):
    """Return the conversation scope before applying any caller-supplied identifier."""
    threads = Conversation.objects.all()
    if user.is_authenticated:
        if user.role == User.Role.ADMINISTRATOR:
            return threads.filter(Q(kind=Conversation.Kind.SUPPORT) | Q(
                kind=Conversation.Kind.DIRECT, participants=user,
            )).distinct()
        return threads.filter(customer=user)
    if guest:
        return threads.filter(guest=guest)
    return threads.none()


def display_name(user):
    """Provide a readable author or colleague name even for accounts without a profile name."""
    return f"{user.first_name} {user.last_name}".strip() or user.email


@transaction.atomic
def open_direct(sender, recipient_id):
    """Resolve an active colleague and reuse the same thread in either direction."""
    recipient = active_admins().exclude(pk=sender.pk).filter(pk=recipient_id).first()
    if recipient is None:
        raise NotFound("Administrator not found.")
    first, second = sorted((sender.pk, recipient.pk))
    thread, created = Conversation.objects.get_or_create(
        identity_key=f"direct.{first}.{second}", defaults={"kind": Conversation.Kind.DIRECT},
    )
    if created:
        thread.participants.add(sender, recipient)
    return thread, created


def publish_after_commit(recipients, event, **data):
    """Send a best-effort change hint after commit. HTTP remains the recovery path."""
    recipients = tuple(set(recipients))
    if not recipients:
        return

    def publish():
        try:
            layer = get_channel_layer()
            for recipient in recipients:
                async_to_sync(layer.group_send)(
                    recipient, {"type": "inbox.update", "payload": {"type": event, **data}},
                )
        except Exception:
            logger.exception("Real-time inbox update could not be sent")

    transaction.on_commit(publish)


def notify(recipients, event_key, kind, title, data, *, push=True):
    """Persist unread records with one row per event and recipient."""
    recipients = tuple(set(recipients))
    Notification.objects.bulk_create([
        Notification(recipient_key=recipient, event_key=event_key, kind=kind, title=title, data=data)
        for recipient in recipients
    ], ignore_conflicts=True)
    if push:
        publish_after_commit(recipients, "notifications.changed")


@transaction.atomic
def send_message(thread, user, guest, *, client_id, body):
    """Serialize sends in a thread and commit the message and inbox entries together."""
    thread = Conversation.objects.select_for_update().get(pk=thread.pk)
    actor = user if user.is_authenticated else None
    sender = account_key(actor) if actor else guest_key(guest)
    message, created = Message.objects.get_or_create(
        conversation=thread, sender_key=sender, client_id=client_id,
        defaults={"author": actor, "sender_name": display_name(actor) if actor else "Guest", "body": body},
    )
    if not created:
        if message.body != body:
            raise MessageConflict("This send key already belongs to a different message.")
        return message, False

    thread.save(update_fields=["updated_at"])
    if thread.kind == Conversation.Kind.DIRECT:
        viewers = {account_key(member) for member in thread.participants.filter(
            is_active=True, role=User.Role.ADMINISTRATOR,
        )}
        recipients = viewers - {sender}
    else:
        staff = {account_key(admin) for admin in active_admins()}
        owner = f"user.{thread.customer_id}" if thread.customer_id else f"guest.{thread.guest_id}"
        viewers = staff | {owner}
        recipients = {owner} if sender in staff else staff
    data = {"conversation_id": str(thread.pk), "message_id": str(message.pk)}
    notify(recipients, f"message.{message.pk}", "message.received", f"Message from {message.sender_name}"[:160], data,
           push=False)
    publish_after_commit(viewers, "conversation.changed", **data)
    return message, True
