"""Exercise the checkout boundary through real cookie-authenticated HTTP requests."""

from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

from django.db import IntegrityError
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.catalog.models import Category, Product, ProductVariant, Size
from apps.inventory.models import Inventory, InventoryReservation
from apps.orders.models import Order, Receipt
from apps.payments.models import Payment
from apps.users.models import User


class CheckoutIntegrationTests(APITestCase):
    """Check that all four modules agree after each terminal checkout outcome."""

    password = "Checkout-customer-76!"

    @classmethod
    def setUpTestData(cls):
        """Create two customers and two variants with independent stock balances."""
        cls.customer = cls.create_customer("buyer", "+233241234620")
        cls.peer = cls.create_customer("peer", "+233241234621")
        category = Category.objects.create(name="Checkout shirts")
        product = Product.objects.create(category=category, name="Home", description="Blue")
        cls.variant = ProductVariant.objects.create(
            product=product, size=Size.objects.create(name="M"), sku="HOME-M", price="25.00",
        )
        cls.other_variant = ProductVariant.objects.create(
            product=product, size=Size.objects.create(name="L"), sku="HOME-L", price="27.00",
        )
        Inventory.objects.create(variant=cls.variant, quantity=2)
        Inventory.objects.create(variant=cls.other_variant, quantity=1)

    @classmethod
    def create_customer(cls, name, phone):
        """Create a verified customer who can sign in with the fixture password."""
        return User.objects.create_user(
            email=f"{name}@checkout.example.test", phone_number=phone,
            password=cls.password, email_is_verified=True,
        )

    def signed_in_client(self, account):
        """Return a client with real access cookies and observable HTTP error responses."""
        client = APIClient(raise_request_exception=False)
        response = client.post(
            "/login/", {"email": account.email, "password": self.password}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", client.cookies)
        return client

    def add_line(self, client, variant, quantity):
        """Set a cart line and return the resulting cart JSON."""
        response = client.put(
            f"/api/orders/cart/lines/{variant.pk}/", {"quantity": quantity}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.json()

    def start(self, client, key=None):
        """Send a checkout start request with a fresh key unless testing a retry."""
        return client.post(
            "/api/checkout/", {"idempotency_key": key or str(uuid4())}, format="json",
        )

    def complete(self, client, order_id, outcome="approved"):
        """Submit the chosen simulator outcome for an order."""
        return client.post(
            f"/api/checkout/{order_id}/complete/", {"outcome": outcome}, format="json",
        )

    def assert_stock(self, quantity):
        """Check the on-hand balance directly to distinguish holds from deductions."""
        self.assertEqual(Inventory.objects.get(variant=self.variant).quantity, quantity)

    def test_cart_quantity_and_ownership(self):
        """A customer can edit their cart without changing another customer's cart."""
        buyer = self.signed_in_client(self.customer)
        other = self.signed_in_client(self.peer)
        self.assertIsNone(buyer.get("/api/orders/cart/").json()["id"])
        self.assertEqual(self.add_line(buyer, self.variant, 2)["total"], "50.00")
        self.assertEqual(other.get("/api/orders/cart/").json()["lines"], [])
        self.assertEqual(self.add_line(buyer, self.variant, 0)["lines"], [])
        self.assertEqual(self.client.get("/api/orders/cart/").status_code, status.HTTP_401_UNAUTHORIZED)

    def test_approval_deducts_stock_and_issues_one_receipt_on_retry(self):
        """An approved simulation freezes pricing and commits exactly one sale and receipt."""
        buyer = self.signed_in_client(self.customer)
        self.add_line(buyer, self.variant, 2)
        key = str(uuid4())
        started = self.start(buyer, key)
        self.assertEqual(started.status_code, status.HTTP_201_CREATED)
        order_id = started.json()["id"]
        replay = self.start(buyer, key)
        self.assertEqual(replay.status_code, status.HTTP_200_OK)
        self.assertEqual(replay.json()["id"], order_id)
        self.assert_stock(2)
        availability = self.client.get(f"/api/product-variants/{self.variant.pk}/availability/")
        self.assertFalse(availability.json()["in_stock"])

        # A catalog price edit after the hold must never change the charged amount.
        ProductVariant.objects.filter(pk=self.variant.pk).update(price="40.00")
        for _ in range(2):
            paid = self.complete(buyer, order_id)
            self.assertEqual(paid.status_code, status.HTTP_200_OK)
            self.assertEqual((paid.json()["state"], paid.json()["total"]), ("paid", "50.00"))
        self.assert_stock(0)
        self.assertEqual(InventoryReservation.objects.get(order_reference=order_id).state, "consumed")
        payment = Payment.objects.get(order_reference=order_id)
        self.assertEqual(payment.amount, Decimal("50.00"))
        self.assertEqual(Receipt.objects.filter(order_id=order_id).count(), 1)
        receipt = buyer.get(f"/api/orders/{order_id}/receipt/")
        self.assertEqual(receipt.status_code, status.HTTP_200_OK)
        self.assertEqual(receipt.json()["payment_reference"], str(payment.pk))
        self.assertEqual(receipt.json()["lines"][0]["unit_price"], "25.00")
        self.assertEqual(self.complete(buyer, order_id, "declined").status_code, status.HTTP_409_CONFLICT)

    def test_decline_releases_hold_without_deducting_or_issuing_receipt(self):
        """A mock decline records the attempt and restores availability."""
        buyer = self.signed_in_client(self.customer)
        self.add_line(buyer, self.variant, 2)
        order_id = self.start(buyer).json()["id"]
        response = self.complete(buyer, order_id, "declined")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["state"], "declined")
        self.assertEqual(Payment.objects.get(order_reference=order_id).outcome, "declined")
        self.assertEqual(InventoryReservation.objects.get(order_reference=order_id).state, "released")
        self.assert_stock(2)
        self.assertFalse(Receipt.objects.filter(order_id=order_id).exists())

    def test_unavailable_line_rolls_back_entire_checkout(self):
        """A shortage on one variant leaves the whole cart editable and creates no holds."""
        buyer = self.signed_in_client(self.customer)
        self.add_line(buyer, self.variant, 1)
        cart = self.add_line(buyer, self.other_variant, 2)
        self.assertEqual(self.start(buyer).status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Order.objects.get(pk=cart["id"]).state, "cart")
        self.assertFalse(InventoryReservation.objects.exists())
        self.assertFalse(Payment.objects.exists())

    def test_expired_checkout_cannot_pay_or_deduct_stock(self):
        """An expired hold is ignored by availability and cannot be settled."""
        buyer = self.signed_in_client(self.customer)
        self.add_line(buyer, self.variant, 2)
        order_id = self.start(buyer).json()["id"]
        past = timezone.now() - timedelta(seconds=1)
        Order.objects.filter(pk=order_id).update(expires_at=past)
        InventoryReservation.objects.filter(order_reference=order_id).update(expires_at=past)
        availability = self.client.get(f"/api/product-variants/{self.variant.pk}/availability/")
        self.assertTrue(availability.json()["in_stock"])
        self.assertEqual(self.complete(buyer, order_id).status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Order.objects.get(pk=order_id).state, "expired")
        self.assertFalse(Payment.objects.exists())
        self.assert_stock(2)

    def test_receipt_failure_rolls_back_all_parts_of_approval(self):
        """A failed receipt insert rolls back the payment and stock deduction."""
        buyer = self.signed_in_client(self.customer)
        self.add_line(buyer, self.variant, 2)
        order_id = self.start(buyer).json()["id"]
        with patch.object(Receipt, "save", side_effect=IntegrityError("Receipt write failed")):
            self.assertEqual(self.complete(buyer, order_id).status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assert_stock(2)
        self.assertFalse(Payment.objects.exists())
        self.assertEqual(Order.objects.get(pk=order_id).state, "pending")
        self.assertEqual(InventoryReservation.objects.get(order_reference=order_id).state, "held")

    def test_checkout_ownership_and_cancellation(self):
        """Another customer cannot read or pay the order. Owner cancellation releases its hold."""
        buyer = self.signed_in_client(self.customer)
        peer = self.signed_in_client(self.peer)
        self.add_line(buyer, self.variant, 2)
        order_id = self.start(buyer).json()["id"]
        self.assertEqual(peer.get(f"/api/orders/{order_id}/").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(peer.get(f"/api/orders/{order_id}/receipt/").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.complete(peer, order_id).status_code, status.HTTP_404_NOT_FOUND)
        self.add_line(peer, self.variant, 2)
        self.assertEqual(self.start(peer).status_code, status.HTTP_409_CONFLICT)
        for _ in range(2):
            self.assertEqual(
                buyer.post(f"/api/checkout/{order_id}/cancel/").json()["state"], "cancelled",
            )
        self.assertEqual(self.start(peer).status_code, status.HTTP_201_CREATED)
        self.assertFalse(Payment.objects.exists())

    @override_settings(CHECKOUT_MOCK_PAYMENTS_ENABLED=False)
    def test_disabled_simulator_does_not_start_checkout(self):
        """Deployments with mock mode disabled reject checkout before it reserves stock."""
        buyer = self.signed_in_client(self.customer)
        cart = self.add_line(buyer, self.variant, 1)
        self.assertEqual(self.start(buyer).status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(Order.objects.get(pk=cart["id"]).state, "cart")
        self.assertFalse(InventoryReservation.objects.exists())
        self.assertFalse(Payment.objects.exists())
