"""Acceptance tests for support, private chat, and notification ownership."""

from contextlib import suppress
from datetime import timedelta
from uuid import uuid4

from asgiref.testing import ApplicationCommunicator
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.management import call_command
from django.db import transaction
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from apps.catalog.models import Category, Product, ProductVariant, Size
from apps.checkout.service import CheckoutService
from apps.inventory.models import Inventory, InventoryReservation
from apps.inventory.reservations import ReservationService
from apps.inventory.service import InventoryService
from apps.orders.service import OrderService

from .models import PendingStockEvent


ROOT = "/api/communication/"
User = get_user_model()


class CommunicationTests(APITestCase):
    """Exercise the public API using the same conversation IDs external clients receive."""

    @classmethod
    def setUpTestData(cls):
        """Create three administrators and two unrelated customers."""
        cls.people = [
            User.objects.create_user(
                email=f"staff-{index}@example.test", password="Only-a-test-password!",
                phone_number=f"+23324123458{index}", email_is_verified=True,
                role=User.Role.ADMINISTRATOR if index < 3 else User.Role.CUSTOMER,
            )
            for index in range(5)
        ]

    def browser(self, index):
        """Return an API client acting as the selected account or a new guest."""
        browser = APIClient()
        if index is not None:
            browser.force_authenticate(self.people[index])
        return browser

    def open_support(self, browser):
        """Start or retrieve the caller's support conversation."""
        result = browser.post(ROOT + "support/", {}, format="json")
        self.assertIn(result.status_code, (200, 201))
        return result.json()["id"]

    def send(self, browser, thread, body, key=None):
        """Send plain text with a retry key chosen by the client."""
        return browser.post(
            f"{ROOT}conversations/{thread}/messages/",
            {"body": body, "client_id": str(key or uuid4())}, format="json",
        )

    def test_guest_retry_and_reply_with_independent_admin_notifications(self):
        """Keep guest history private, notify every admin, and deduplicate retries."""
        guest = self.browser(None)
        thread = self.open_support(guest)
        self.assertEqual(self.open_support(guest), thread)
        key = uuid4()
        self.assertEqual(self.send(guest, thread, "Is this shirt available?", key).status_code, 201)
        self.assertEqual(self.send(guest, thread, "Is this shirt available?", key).status_code, 200)
        self.assertEqual(self.send(guest, thread, "Different text", key).status_code, 409)
        history = f"{ROOT}conversations/{thread}/messages/"
        self.assertEqual(self.browser(None).get(history).status_code, 404)
        self.assertEqual(self.browser(3).get(history).status_code, 404)
        for index in range(3):
            admin = self.browser(index)
            alerts = admin.get(ROOT + "notifications/").json()
            self.assertEqual(alerts["count"], 1)
            if index == 0:
                alert = alerts["results"][0]["id"]
                self.assertEqual(admin.post(f"{ROOT}notifications/{alert}/read/").status_code, 200)
                self.assertEqual(admin.get(ROOT + "notifications/unread/").json()["count"], 0)
            else:
                self.assertEqual(admin.get(ROOT + "notifications/unread/").json()["count"], 1)
        self.assertEqual(self.send(self.browser(0), thread, "Yes, in medium.").status_code, 201)
        self.assertEqual(guest.get(history).json()["count"], 2)
        self.assertEqual(guest.get(ROOT + "notifications/unread/").json()["count"], 1)

    def test_private_chat_reuses_pair_and_excludes_other_administrators(self):
        """Allow only the two participants to access a private conversation."""
        sender, recipient, outsider = (self.browser(index) for index in range(3))
        path = ROOT + "direct/"
        opened = sender.post(path, {"recipient": self.people[1].pk}, format="json")
        self.assertEqual(opened.status_code, 201)
        thread = opened.json()["id"]
        self.assertEqual(recipient.post(path, {"recipient": self.people[0].pk}).json()["id"], thread)
        self.assertEqual(self.send(sender, thread, "Can you review this order?").status_code, 201)
        self.assertEqual(outsider.get(f"{ROOT}conversations/{thread}/messages/").status_code, 404)
        self.assertEqual(outsider.get(ROOT + "notifications/unread/").json()["count"], 0)
        self.assertEqual(recipient.get(ROOT + "notifications/unread/").json()["count"], 1)

    def test_customer_support_and_notification_ownership(self):
        """Expose support replies to their customer without leaking to another account."""
        customer, stranger, admin = self.browser(3), self.browser(4), self.browser(0)
        thread = self.open_support(customer)
        self.assertEqual(self.send(customer, thread, "Where is my order?").status_code, 201)
        self.assertEqual(self.send(admin, thread, "I will check it.").status_code, 201)
        alerts = customer.get(ROOT + "notifications/").json()
        self.assertEqual(alerts["count"], 1)
        alert = alerts["results"][0]["id"]
        self.assertEqual(stranger.post(f"{ROOT}notifications/{alert}/read/").status_code, 404)
        self.assertEqual(stranger.get(ROOT + "notifications/").json()["count"], 0)

    def test_guest_write_requires_csrf_and_issues_http_only_cookie(self):
        """Verify unauthenticated clients still need valid CSRF protection."""
        browser = APIClient(enforce_csrf_checks=True)
        self.assertEqual(browser.post(ROOT + "support/").status_code, 403)
        token = browser.get("/api/csrf/").json()["csrf_token"]
        opened = browser.post(ROOT + "support/", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(opened.status_code, 201)
        self.assertTrue(opened.cookies["store_support"]["httponly"])
        self.assertGreater(int(opened.cookies["store_support"]["max-age"]), 0)

    def variant(self):
        """Create a variant with seven available units, above the alert threshold."""
        category = Category.objects.create(name="Alerts")
        product = Product.objects.create(category=category, name="Home shirt")
        variant = ProductVariant.objects.create(
            product=product, size=Size.objects.create(name="M"), sku="ALERT-M", price="20.00",
        )
        Inventory.objects.create(variant=variant, quantity=7)
        return variant

    def test_checkout_records_customer_notifications_once_through_retries(self):
        """Notify only the customer when checkout starts and payment settles."""
        customer = self.people[3]
        OrderService.set_line(customer, self.variant().pk, 1)
        key = uuid4()
        order, _ = CheckoutService.start(customer, key)
        CheckoutService.start(customer, key)
        CheckoutService.complete(customer, order.pk, "approved")
        CheckoutService.complete(customer, order.pk, "approved")
        notices = self.browser(3).get(ROOT + "notifications/").json()["results"]
        self.assertCountEqual(
            [item["kind"] for item in notices], ["checkout.started", "payment.approved", "order.paid"],
        )
        self.assertEqual(self.browser(4).get(ROOT + "notifications/").json()["count"], 0)
        self.assertEqual(self.browser(0).get(ROOT + "notifications/").json()["count"], 0)

    def test_stock_transition_recovery_and_rollback(self):
        """Queue real threshold crossings and discard those from rolled-back checkout."""
        variant = self.variant()
        order = uuid4()
        expires = timezone.now() + timedelta(minutes=5)
        with suppress(RuntimeError), transaction.atomic():
            ReservationService.reserve(order, {variant.pk: 3}, expires)
            raise RuntimeError("Rollback checkout")
        self.assertFalse(PendingStockEvent.objects.exists())
        ReservationService.reserve(order, {variant.pk: 3}, expires)
        InventoryService.adjust(
            variant_id=variant.pk, actor=self.people[0], delta=-1, reason="Stock count", idempotency_key=uuid4(),
        )
        self.assertEqual(PendingStockEvent.objects.count(), 1)
        second = uuid4()
        ReservationService.reserve(second, {variant.pk: 3}, expires)
        self.assertEqual(PendingStockEvent.objects.count(), 2)
        InventoryReservation.objects.filter(order_reference__in=[order, second]).update(
            expires_at=timezone.now() - timedelta(seconds=1),
        )
        call_command("process_communication")
        ReservationService.reserve(uuid4(), {variant.pk: 2}, expires)
        call_command("process_communication")
        call_command("process_communication")
        for index in range(3):
            notices = self.browser(index).get(ROOT + "notifications/").json()["results"]
            self.assertCountEqual([item["kind"] for item in notices], ["stock.low", "stock.out", "stock.low"])
        self.assertEqual(self.browser(3).get(ROOT + "notifications/").json()["count"], 0)


@override_settings(CHANNEL_LAYERS={"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}})
class CommunicationSocketTests(TransactionTestCase):
    """Exercise routed handshakes and committed broadcasts without a listening server."""

    def setUp(self):
        """Create a cookie-authenticated administrator and a guest conversation."""
        self.staff = User.objects.create_user(
            email="realtime-staff@example.test", password="Only-a-test-password!",
            phone_number="+233241234574", email_is_verified=True, role=User.Role.ADMINISTRATOR,
        )
        self.cookie = f"{settings.AUTH_COOKIE_ACCESS}={AccessToken.for_user(self.staff)}"
        self.browser = APIClient()
        self.thread = self.browser.post(ROOT + "support/").json()["id"]

    async def socket(self, origin, cookie):
        """Send the initial handshake through the actual ASGI router."""
        from backend.asgi import application

        connection = ApplicationCommunicator(application, {
            "type": "websocket", "path": "/ws/communication/", "subprotocols": [],
            "headers": [(b"origin", origin.encode()), (b"cookie", cookie.encode())],
        })
        await connection.send_input({"type": "websocket.connect"})
        return connection, await connection.receive_output()

    async def test_push_after_commit_and_origin_rejection(self):
        """Deliver a real support update and reject an untrusted or invalid handshake."""
        for origin, cookie in [
            ("https://untrusted.example.test", self.cookie),
            ("http://localhost:8000", f"{settings.AUTH_COOKIE_ACCESS}=invalid"),
        ]:
            denied, response = await self.socket(origin, cookie)
            self.assertEqual(response["type"], "websocket.close")
            await denied.send_input({"type": "websocket.disconnect", "code": 1000})
            await denied.wait()

        accepted, response = await self.socket("http://localhost:8000", self.cookie)
        self.assertEqual(response["type"], "websocket.accept")
        try:
            result = await database_sync_to_async(self.browser.post)(
                f"{ROOT}conversations/{self.thread}/messages/",
                {"body": "Hello", "client_id": str(uuid4())}, format="json",
            )
            self.assertEqual(result.status_code, 201)
            event = await accepted.receive_output()
            self.assertIn("conversation.changed", event["text"])
            self.assertIn(self.thread, event["text"])
        finally:
            await accepted.send_input({"type": "websocket.disconnect", "code": 1000})
            await accepted.wait()

    async def test_guest_receives_support_reply_and_recovers_history(self):
        """Verify a guest-owned socket receives a reply, with durable history after disconnect."""
        guest_cookie = f"store_support={self.browser.cookies['store_support'].value}"
        connection, response = await self.socket("http://localhost:8000", guest_cookie)
        self.assertEqual(response["type"], "websocket.accept")
        try:
            admin = APIClient()
            admin.force_authenticate(self.staff)
            reply = await database_sync_to_async(admin.post)(
                f"{ROOT}conversations/{self.thread}/messages/",
                {"body": "Thanks for contacting us.", "client_id": str(uuid4())}, format="json",
            )
            self.assertEqual(reply.status_code, 201)
            event = await connection.receive_output()
            self.assertIn(str(reply.json()["id"]), event["text"])
        finally:
            await connection.send_input({"type": "websocket.disconnect", "code": 1000})
            await connection.wait()
        history = await database_sync_to_async(self.browser.get)(f"{ROOT}conversations/{self.thread}/messages/")
        self.assertEqual(history.json()["results"][0]["body"], "Thanks for contacting us.")
