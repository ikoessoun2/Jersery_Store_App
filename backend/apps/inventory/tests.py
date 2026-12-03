"""Acceptance tests for stock availability, adjustments, and consistency."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import IntegrityError, close_old_connections, connections
from rest_framework import status
from rest_framework.test import APIClient, APITestCase, APITransactionTestCase

from apps.catalog.models import Category, Product, ProductVariant, Size

from .models import Inventory


User = get_user_model()
PASSWORD = "Inventory-acceptance-93!"


def create_account(role, suffix):
    """Create an active, verified account that can log in through the API."""
    return User.objects.create_user(
        email=f"{role.lower()}@inventory.example.test",
        phone_number=f"+2332412346{suffix}",
        role=role,
        password=PASSWORD,
        email_is_verified=True,
    )


def create_variant(product, size_name):
    """Create an independent size and SKU under the supplied product."""
    size = Size.objects.create(name=size_name)
    return ProductVariant.objects.create(
        product=product, size=size, sku=f"HOME-{size_name}", price="45.00",
    )


def create_product():
    """Create the active product used by the inventory fixtures."""
    category = Category.objects.create(name="Inventory jerseys")
    return Product.objects.create(category=category, name="Home", description="Blue")


def adjustment_payload(delta, *, reason="Stock count correction"):
    """Return a signed adjustment with a fresh idempotency key."""
    return {"delta": delta, "reason": reason, "idempotency_key": str(uuid4())}


def adjustment_history():
    """Return the proposed adjustment model after its API becomes available."""
    return apps.get_model("inventory", "InventoryAdjustment").objects


class InventoryAcceptanceTests(APITestCase):
    """Check inventory behavior through the same endpoints clients will use."""

    @classmethod
    def setUpTestData(cls):
        """Create two sizes, two roles, and one empty stock position."""
        cls.product = create_product()
        cls.variant = create_variant(cls.product, "M")
        cls.other_variant = create_variant(cls.product, "L")
        cls.administrator = create_account(User.Role.ADMINISTRATOR, "01")
        cls.customer = create_account(User.Role.CUSTOMER, "02")

    def signed_in_client(self, account, *, raise_request_exception=True):
        """Obtain a real session cookie for role-based requests."""
        client = APIClient(raise_request_exception=raise_request_exception)
        response = client.post(
            "/login/", {"email": account.email, "password": PASSWORD}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", client.cookies)
        return client

    def stock_url(self, variant=None):
        """Return the administrator stock endpoint for a variant ID."""
        variant_id = self.variant.pk if variant is None else variant.pk
        return f"/api/inventory/{variant_id}/"

    def availability_url(self, variant_id=None):
        """Return the public availability endpoint for the selected variant."""
        if variant_id is None:
            variant_id = self.variant.pk
        return f"/api/product-variants/{variant_id}/availability/"

    def post_adjustment(self, client, payload):
        """Submit a signed stock change through the mounted endpoint."""
        return client.post(f"{self.stock_url()}adjustments/", payload, format="json")

    def assert_stock(self, expected):
        """Read persisted stock to verify the balance independently of the response."""
        self.assertEqual(Inventory.objects.get(variant=self.variant).quantity, expected)

    def test_INV_01_public_availability_for_missing_zero_and_positive_stock(self):
        """INV-01. All roles see the same stock flag, and reads never create inventory."""
        clients = (
            self.client, self.signed_in_client(self.customer),
            self.signed_in_client(self.administrator),
        )
        for quantity, expected in ((None, False), (0, False), (4, True)):
            if quantity is not None:
                Inventory.objects.update_or_create(
                    variant=self.variant, defaults={"quantity": quantity},
                )
            for client in clients:
                with self.subTest(quantity=quantity, authenticated=bool(client.cookies)):
                    response = client.get(self.availability_url())
                    self.assertEqual(response.status_code, status.HTTP_200_OK)
                    self.assertEqual(
                        response.json(), {"variant_id": self.variant.pk, "in_stock": expected},
                    )
                    self.assertEqual(Inventory.objects.filter(variant=self.variant).count(), int(quantity is not None))

    def test_INV_01_missing_and_hidden_variants_return_404(self):
        """INV-01. Stock on a deleted product is private, even if units remain."""
        Inventory.objects.create(variant=self.variant, quantity=4)
        # A missing route would otherwise satisfy every expected 404 in this test.
        visible = self.client.get(self.availability_url())
        self.assertEqual(visible.status_code, status.HTTP_200_OK)
        self.product.deleted = True
        self.product.save(update_fields=["deleted"])
        for variant_id in (0, self.variant.pk):
            with self.subTest(variant_id=variant_id):
                self.assertEqual(
                    self.client.get(self.availability_url(variant_id)).status_code,
                    status.HTTP_404_NOT_FOUND,
                )

    def test_INV_02_administrator_reads_exact_counts_and_adjusts_stock(self):
        """INV-02. The administrator sees zero before receiving stock, without a read-side insert."""
        client = self.signed_in_client(self.administrator)
        response = client.get(self.stock_url())
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["quantity"], 0)
        self.assertFalse(Inventory.objects.filter(variant=self.variant).exists())

        adjusted = self.post_adjustment(client, adjustment_payload(7))
        self.assertEqual(adjusted.status_code, status.HTTP_201_CREATED)
        response = client.get(self.stock_url())
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["quantity"], 7)
        self.assert_stock(7)

    def test_INV_02_guest_and_customer_cannot_read_exact_stock_or_write(self):
        """INV-02. Guests get 401 and customers get 403 without changing stock or audit history."""
        Inventory.objects.create(variant=self.variant, quantity=5)
        for client, expected in (
            (self.client, status.HTTP_401_UNAUTHORIZED),
            (self.signed_in_client(self.customer), status.HTTP_403_FORBIDDEN),
        ):
            with self.subTest(status_code=expected, operation="read"):
                self.assertEqual(client.get(self.stock_url()).status_code, expected)
            with self.subTest(status_code=expected, operation="adjust"):
                payload = adjustment_payload(2)
                response = self.post_adjustment(client, payload)
                self.assert_stock(5)
                self.assertEqual(response.status_code, expected)
                self.assertFalse(adjustment_history().filter(idempotency_key=payload["idempotency_key"]).exists())

    def test_INV_03_receipts_and_removals_only_change_the_selected_variant(self):
        """INV-03. Initial stock creates one row, and later adjustments can reach zero."""
        Inventory.objects.create(variant=self.other_variant, quantity=11)
        client = self.signed_in_client(self.administrator)
        for delta, quantity in ((5, 5), (2, 7), (-7, 0)):
            with self.subTest(delta=delta):
                response = self.post_adjustment(client, adjustment_payload(delta))
                self.assertEqual(response.status_code, status.HTTP_201_CREATED)
                self.assertEqual(response.json()["quantity"], quantity)
                self.assert_stock(quantity)
                self.assertEqual(Inventory.objects.get(variant=self.other_variant).quantity, 11)

    def test_INV_04_rejects_zero_fractional_and_malformed_deltas(self):
        """INV-04. Invalid deltas return 400 without creating a stock position or an audit row."""
        client = self.signed_in_client(self.administrator)
        for delta in (0, 1.5, "invalid"):
            with self.subTest(delta=delta):
                payload = adjustment_payload(delta)
                response = self.post_adjustment(client, payload)
                self.assertFalse(Inventory.objects.filter(variant=self.variant).exists())
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertFalse(adjustment_history().filter(idempotency_key=payload["idempotency_key"]).exists())

    def test_INV_04_insufficient_stock_rejects_removal(self):
        """INV-04. Removing more than the current balance returns 409 with no side effects."""
        Inventory.objects.create(variant=self.variant, quantity=2)
        client = self.signed_in_client(self.administrator)
        payload = adjustment_payload(-3)
        response = self.post_adjustment(client, payload)
        self.assert_stock(2)
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertFalse(adjustment_history().filter(idempotency_key=payload["idempotency_key"]).exists())

    def test_INV_05_records_adjustment_actor_reason_time_and_balance(self):
        """INV-05. A successful adjustment writes attributable history and the resulting quantity."""
        Inventory.objects.create(variant=self.variant, quantity=4)
        client = self.signed_in_client(self.administrator)
        payload = adjustment_payload(-1, reason="Damaged item")
        response = self.post_adjustment(client, payload)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.json()["quantity"], 3)
        self.assert_stock(3)
        entry = adjustment_history().get(idempotency_key=payload["idempotency_key"])
        self.assertEqual(entry.variant_id, self.variant.pk)
        self.assertEqual(entry.created_by_id, self.administrator.pk)
        self.assertEqual((entry.delta, entry.reason, entry.resulting_quantity), (-1, "Damaged item", 3))
        self.assertIsNotNone(entry.created_at)

    def test_INV_05_stock_change_rolls_back_when_history_write_fails(self):
        """INV-05. A failing audit write leaves the original balance intact."""
        Inventory.objects.create(variant=self.variant, quantity=4)
        client = self.signed_in_client(self.administrator, raise_request_exception=False)
        self.assertEqual(client.get(self.stock_url()).status_code, status.HTTP_200_OK)
        payload = adjustment_payload(2)

        # Fail exactly at the audit insertion so the request tests the write transaction.
        with patch.object(adjustment_history().model, "save", side_effect=IntegrityError("Audit write failed")):
            response = self.post_adjustment(client, payload)

        self.assertGreaterEqual(response.status_code, 500)
        self.assert_stock(4)
        self.assertFalse(adjustment_history().filter(idempotency_key=payload["idempotency_key"]).exists())

    def test_INV_06_replay_returns_original_result_without_applying_delta_again(self):
        """INV-06. Replay returns the original balance even after a later movement."""
        client = self.signed_in_client(self.administrator)
        payload = adjustment_payload(5)
        first = self.post_adjustment(client, payload)
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.post_adjustment(client, adjustment_payload(2)).status_code, status.HTTP_201_CREATED)

        replay = self.post_adjustment(client, payload)
        self.assertEqual(replay.status_code, status.HTTP_200_OK)
        self.assertEqual(replay.json(), first.json())
        self.assert_stock(7)
        self.assertEqual(adjustment_history().filter(idempotency_key=payload["idempotency_key"]).count(), 1)

    def test_INV_06_reused_key_with_different_payload_returns_conflict(self):
        """INV-06. A reused key cannot apply a different stock movement."""
        client = self.signed_in_client(self.administrator)
        payload = adjustment_payload(5)
        self.assertEqual(self.post_adjustment(client, payload).status_code, status.HTTP_201_CREATED)

        response = self.post_adjustment(client, {**payload, "delta": 2})
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assert_stock(5)
        self.assertEqual(adjustment_history().filter(idempotency_key=payload["idempotency_key"]).count(), 1)

    def test_INV_07_catalog_delete_cannot_remove_stocked_variant(self):
        """INV-07. A catalog delete cannot destroy a variant with an inventory row."""
        inventory = Inventory.objects.create(variant=self.variant, quantity=4)
        client = self.signed_in_client(self.administrator)
        response = client.delete(f"/api/product-variants/{self.variant.pk}/")
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        inventory.refresh_from_db()
        self.assertEqual(inventory.quantity, 4)
        self.assertTrue(ProductVariant.objects.filter(pk=self.variant.pk).exists())


class InventoryConcurrencyTests(APITransactionTestCase):
    """Use separate committed PostgreSQL connections for competing stock writes."""

    def setUp(self):
        """Create a variant and an administrator whose session can make both requests."""
        self.variant = create_variant(create_product(), "M")
        administrator = create_account(User.Role.ADMINISTRATOR, "01")
        response = self.client.post(
            "/login/", {"email": administrator.email, "password": PASSWORD}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.access_token = self.client.cookies["access_token"].value

    def perform_concurrent_adjustments(self, payloads):
        """Release both clients together and close each worker's database connection."""
        start = Barrier(len(payloads))
        url = f"/api/inventory/{self.variant.pk}/adjustments/"

        def submit(payload):
            """Submit using a thread-local client after both workers are ready."""
            close_old_connections()
            try:
                client = APIClient(raise_request_exception=False)
                client.cookies["access_token"] = self.access_token
                start.wait(timeout=5)
                return client.post(url, payload, format="json").status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=len(payloads)) as pool:
            return list(pool.map(submit, payloads))

    def test_INV_07_concurrent_first_receipts_do_not_lose_updates(self):
        """INV-07. Concurrent first receipts produce one stock row with both movements."""
        statuses = self.perform_concurrent_adjustments(
            [adjustment_payload(3), adjustment_payload(4)],
        )
        self.assertCountEqual(statuses, [status.HTTP_201_CREATED, status.HTTP_201_CREATED])
        self.assertEqual(Inventory.objects.get(variant=self.variant).quantity, 7)
        self.assertEqual(adjustment_history().filter(variant=self.variant).count(), 2)

    def test_INV_07_concurrent_removals_cannot_take_balance_below_zero(self):
        """INV-07. Only one request can remove the last available unit."""
        Inventory.objects.create(variant=self.variant, quantity=1)
        statuses = self.perform_concurrent_adjustments(
            [adjustment_payload(-1), adjustment_payload(-1)],
        )
        self.assertCountEqual(statuses, [status.HTTP_201_CREATED, status.HTTP_409_CONFLICT])
        self.assertEqual(Inventory.objects.get(variant=self.variant).quantity, 0)
        self.assertEqual(adjustment_history().filter(variant=self.variant).count(), 1)