"""Public HTTP representations for conversation and notification clients."""

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Conversation, Message, Notification
from .service import display_name


class ConversationSerializer(serializers.ModelSerializer):
    """Show the peer or support label without exposing guest credentials."""

    title = serializers.SerializerMethodField()

    @extend_schema_field(serializers.CharField)
    def get_title(self, thread):
        """Choose a label suited to the current viewer."""
        user = self.context["request"].user
        if thread.kind == Conversation.Kind.DIRECT:
            return next((display_name(peer) for peer in thread.participants.all() if peer.pk != user.pk), "Private chat")
        if user.is_authenticated and user.role == user.Role.ADMINISTRATOR:
            return display_name(thread.customer) if thread.customer else f"Guest · {str(thread.id)[:8]}"
        return "Store support"

    class Meta:
        model = Conversation
        fields = ("id", "kind", "title", "updated_at")


class MessageSerializer(serializers.ModelSerializer):
    """Return the message and whether it belongs to the viewing identity."""

    mine = serializers.SerializerMethodField()

    @extend_schema_field(serializers.BooleanField)
    def get_mine(self, message):
        """Compare the stored sender to the authenticated viewer."""
        return message.sender_key == self.context["identity_key"]

    class Meta:
        model = Message
        fields = ("id", "body", "sender_name", "mine", "created_at")


class SendSerializer(serializers.Serializer):
    """Require a retry identifier and nonempty plain text."""

    client_id = serializers.UUIDField()
    body = serializers.CharField(max_length=4000)


class DirectSerializer(serializers.Serializer):
    """Identify the active administrator selected from the colleague directory."""

    recipient = serializers.IntegerField(min_value=1, max_value=9223372036854775807)


class ColleagueSerializer(serializers.Serializer):
    """Expose the minimum profile information needed to select a chat partner."""

    id = serializers.IntegerField()
    name = serializers.CharField()


class NotificationSerializer(serializers.ModelSerializer):
    """Expose an event with its category, reference data, and personal read state."""

    class Meta:
        model = Notification
        fields = ("id", "kind", "title", "data", "created_at", "read_at")


class UnreadSerializer(serializers.Serializer):
    """Return the total number of unread entries for the calling identity."""

    count = serializers.IntegerField()
