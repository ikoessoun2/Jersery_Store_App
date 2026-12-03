"""REST API for external store clients and the administrative workspace."""

from django.db.models import Q
from django.utils import timezone
from django.utils.cache import add_never_cache_headers
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import generics
from rest_framework.exceptions import NotFound, NotAuthenticated, PermissionDenied
from rest_framework.permissions import AllowAny, BasePermission
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from backend.pagination import AdministrativePagination

from .identity import GUEST_COOKIE, User, account_key, active_admins, guest_key, issue_guest_cookie, new_guest, resolve_guest
from .models import Conversation, Message, Notification
from .serializer import (
    ColleagueSerializer, ConversationSerializer, DirectSerializer, MessageSerializer,
    NotificationSerializer, SendSerializer, UnreadSerializer,
)
from .service import display_name, open_direct, publish_after_commit, send_message, visible_conversations


TAG = ["Communication"]
GUEST_PARAMETER = OpenApiParameter(
    GUEST_COOKIE, str, OpenApiParameter.COOKIE,
    description="Guest identity issued by POST /api/communication/support/.",
)


class AdministratorOnly(BasePermission):
    """Allow staff-only operations for active administrator accounts."""

    def has_permission(self, request, view):
        """Check the current account before performing any staff operation."""
        user = request.user
        return bool(user.is_authenticated and user.is_active and user.role == User.Role.ADMINISTRATOR)


class CommunicationView(generics.GenericAPIView):
    """Resolve the caller consistently and keep private content out of HTTP caches."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    pagination_class = AdministrativePagination

    def initial(self, request, *args, **kwargs):
        """Prefer a signed-in account and resolve a guest cookie for anonymous requests."""
        super().initial(request, *args, **kwargs)
        self.guest = None if request.user.is_authenticated else resolve_guest(request.COOKIES.get(GUEST_COOKIE))
        self.identity_key = (
            account_key(request.user) if request.user.is_authenticated
            else guest_key(self.guest) if self.guest else None
        )

    def finalize_response(self, request, response, *args, **kwargs):
        """Prevent caching of personalized responses and guest credentials."""
        response = super().finalize_response(request, response, *args, **kwargs)
        add_never_cache_headers(response)
        return response

    def get_serializer_context(self):
        """Include the verified identity for identifying the viewer's own messages."""
        return {**super().get_serializer_context(), "identity_key": getattr(self, "identity_key", None)}

    def threads(self):
        """Return conversations the caller may access."""
        return visible_conversations(self.request.user, self.guest)

    def inbox(self):
        """Require a verified identity before looking up notification records."""
        if not self.identity_key:
            raise NotAuthenticated("Sign in or open a support conversation first.")
        return Notification.objects.filter(recipient_key=self.identity_key)

class SupportView(CommunicationView):
    """Open or resume the support thread owned by a customer or guest."""

    serializer_class = ConversationSerializer
    throttle_scope = "support_open"

    @extend_schema(tags=TAG, request=None, parameters=[GUEST_PARAMETER], responses={
        200: ConversationSerializer, 201: ConversationSerializer, 403: None, 429: None,
    })
    def post(self, request):
        """Issue a guest cookie on first contact and reuse the thread on later calls."""
        token = None
        if request.user.is_authenticated:
            if request.user.role != User.Role.CUSTOMER:
                raise PermissionDenied("Administrators reply from the support inbox.")
            key, owner = self.identity_key, {"customer": request.user}
        else:
            guest = self.guest
            if guest is None:
                guest, token = new_guest()
            key, owner = guest_key(guest), {"guest": guest}
        thread, created = Conversation.objects.get_or_create(
            identity_key=key, defaults={"kind": Conversation.Kind.SUPPORT, **owner},
        )
        response = Response(self.get_serializer(thread).data, status=201 if created else 200)
        if token:
            issue_guest_cookie(response, token)
        return response


class DirectView(CommunicationView):
    """Start or reopen an administrator-to-administrator conversation."""

    permission_classes = [AdministratorOnly]
    serializer_class = ConversationSerializer

    @extend_schema(tags=TAG, request=DirectSerializer, responses={
        200: ConversationSerializer, 201: ConversationSerializer, 404: None,
    })
    def post(self, request):
        """Validate the selected colleague and return the private thread."""
        payload = DirectSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        thread, created = open_direct(request.user, payload.validated_data["recipient"])
        return Response(self.get_serializer(thread).data, status=201 if created else 200)


@extend_schema_view(get=extend_schema(tags=TAG, parameters=[
    OpenApiParameter("search", str, description="Search active administrators by name or email."),
]))
class ColleagueList(CommunicationView, generics.ListAPIView):
    """List searchable active colleagues for the private-chat picker."""

    permission_classes = [AdministratorOnly]
    serializer_class = ColleagueSerializer

    def get_queryset(self):
        """Use a bounded search term and exclude the signed-in administrator."""
        search = self.request.query_params.get("search", "").strip()[:100]
        return active_admins().exclude(pk=self.request.user.pk).filter(
            Q(first_name__icontains=search) | Q(last_name__icontains=search) | Q(email__icontains=search)
        ).order_by("first_name", "last_name", "pk")

    def list(self, request, *args, **kwargs):
        """Serialize the current page using readable colleague names."""
        page = self.paginate_queryset(self.get_queryset())
        return self.get_paginated_response([{"id": person.pk, "name": display_name(person)} for person in page])


@extend_schema_view(get=extend_schema(tags=TAG, parameters=[GUEST_PARAMETER, OpenApiParameter(
    "kind", str, enum=Conversation.Kind.values, description="Optional conversation category.",
)]))
class ConversationList(CommunicationView, generics.ListAPIView):
    """List the caller's visible conversations, with the most recent activity first."""

    serializer_class = ConversationSerializer
    queryset = Conversation.objects.none()

    def get_queryset(self):
        """Apply the optional category within the caller's authorized scope."""
        rows = self.threads().select_related("customer").prefetch_related("participants")
        if kind := self.request.query_params.get("kind"):
            rows = rows.filter(kind=kind)
        return rows.order_by("-updated_at", "-pk")


class ConversationDetail(CommunicationView):
    """Resolve a specific thread when opening an external link or notification."""

    serializer_class = ConversationSerializer

    @extend_schema(tags=TAG, parameters=[GUEST_PARAMETER], responses={200: ConversationSerializer, 404: None})
    def get(self, request, thread_id):
        """Return the conversation only if the caller can view it."""
        thread = self.threads().filter(pk=thread_id).select_related("customer").prefetch_related("participants").first()
        if thread is None:
            raise NotFound("Conversation not found.")
        return Response(self.get_serializer(thread).data)


class MessageView(CommunicationView, generics.ListAPIView):
    """List and send messages for a single authorized conversation."""

    serializer_class = MessageSerializer
    queryset = Message.objects.none()

    def get_throttles(self):
        """Apply message rate limits to writes without slowing history reads."""
        self.throttle_scope = "message_send" if self.request.method == "POST" else None
        return super().get_throttles()

    def thread(self):
        """Return a thread from the caller's scope without disclosing private IDs."""
        thread = self.threads().filter(pk=self.kwargs["thread_id"]).first()
        if thread is None:
            raise NotFound("Conversation not found.")
        return thread

    def get_queryset(self):
        """Page newest messages first so opening a thread loads recent activity."""
        return self.thread().messages.order_by("-created_at", "-pk")

    @extend_schema(tags=TAG, parameters=[GUEST_PARAMETER])
    def get(self, request, *args, **kwargs):
        """Return one page of visible conversation history."""
        return super().get(request, *args, **kwargs)

    @extend_schema(tags=TAG, parameters=[GUEST_PARAMETER], request=SendSerializer, responses={
        200: MessageSerializer, 201: MessageSerializer, 400: None, 404: None, 409: None, 429: None,
    })
    def post(self, request, thread_id):
        """Store a new message or replay an identical send."""
        thread = self.thread()
        payload = SendSerializer(data=request.data)
        payload.is_valid(raise_exception=True)
        message, created = send_message(thread, request.user, self.guest, **payload.validated_data)
        return Response(self.get_serializer(message).data, status=201 if created else 200)


@extend_schema_view(get=extend_schema(tags=TAG, parameters=[GUEST_PARAMETER, OpenApiParameter(
    "unread", bool, description="Pass true to show only unread notifications.",
)]))
class NotificationList(CommunicationView, generics.ListAPIView):
    """List persistent notifications belonging to the current recipient."""

    serializer_class = NotificationSerializer
    queryset = Notification.objects.none()

    def get_queryset(self):
        """Sort newest first and support an unread-only view."""
        inbox = self.inbox()
        if self.request.query_params.get("unread", "").lower() == "true":
            inbox = inbox.filter(read_at=None)
        return inbox.order_by("-created_at", "-pk")


class UnreadView(CommunicationView):
    """Provide an authoritative unread count for the notification bell."""

    @extend_schema(tags=TAG, parameters=[GUEST_PARAMETER], responses={200: UnreadSerializer, 401: None})
    def get(self, request):
        """Count unread notifications for the verified recipient."""
        return Response({"count": self.inbox().filter(read_at=None).count()})


class ReadView(CommunicationView):
    """Mark a notification read for its recipient."""

    serializer_class = NotificationSerializer

    @extend_schema(tags=TAG, parameters=[GUEST_PARAMETER], request=None, responses={
        200: NotificationSerializer, 401: None, 404: None,
    })
    def post(self, request, notice_id):
        """Keep the original read timestamp on retries and refresh other open tabs."""
        query = self.inbox().filter(pk=notice_id)
        if query.filter(read_at=None).update(read_at=timezone.now()):
            publish_after_commit([self.identity_key], "notifications.changed")
        notice = query.first()
        if notice is None:
            raise NotFound("Notification not found.")
        return Response(self.get_serializer(notice).data)
