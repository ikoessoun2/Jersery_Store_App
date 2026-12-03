"""Verify the admin read API and backward-compatible catalog list behavior."""

from datetime import timedelta
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.catalog.models import Category, Product, ProductVariant, Size
from apps.inventory.models import Inventory, InventoryReservation
from apps.orders.models import Order
from apps.payments.models import Payment


User = get_user_model()


class BackofficeTests(APITestCase):
    """Cover operational reads, access boundaries, and KPI definitions."""

    @classmethod
    def setUpTestData(cls):
        """Create search targets, inventory holds, and simulated checkout history."""
        cls.admin = User.objects.create_user(
            email="operator@example.test", phone_number="+23311110001",
            role=User.Role.ADMINISTRATOR,
        )
        cls.customer = User.objects.create_user(
            email="buyer@example.test", phone_number="+23311110002", first_name="Sam",
        )
        category = Category.objects.create(name="Match kits")
        Category.objects.create(name="Training gear")
        product = Product.objects.create(category=category, name="Home shirt", description="Blue")
        cls.variant = ProductVariant.objects.create(
            product=product, size=Size.objects.create(name="Medium"), sku="HOME-M", price="20.00",
        )
        Inventory.objects.create(variant=cls.variant, quantity=5)
        now = timezone.now()
        for delta in (timedelta(minutes=5), timedelta(minutes=-5)):
            InventoryReservation.objects.create(
                variant=cls.variant, order_reference=uuid4(), quantity=2, expires_at=now + delta,
            )
        cls.order = Order.objects.create(customer=cls.customer, state=Order.State.PAID, total="20.00")
        Order.objects.create(customer=cls.customer)
        Payment.objects.create(order_reference=cls.order.pk, amount="20.00", currency="GBP", outcome="approved")
        Payment.objects.create(order_reference=uuid4(), amount="30.00", currency="GBP", outcome="declined")

    def test_catalog_keeps_raw_lists_and_supports_search_and_pages(self):
        """Existing readers receive arrays while administrative searches can request pages."""
        raw = self.client.get("/api/categories/")
        self.assertIsInstance(raw.json(), list)
        page = self.client.get("/api/categories/", {"search": "kits", "page": 1, "page_size": 1})
        self.assertEqual(page.status_code, status.HTTP_200_OK)
        self.assertEqual(page.json()["count"], 1)
        self.assertEqual(page.json()["results"][0]["name"], "Match kits")
        self.assertEqual(
            self.client.get("/api/products/", {"search": "missing", "page": 1}).json()["results"], [],
        )

    def test_account_search_respects_the_selected_role(self):
        """Name search is paginated and cannot return an account from another role."""
        self.client.force_authenticate(self.admin)
        page = self.client.get("/api/users/customer/", {"search": "sam", "page_size": 1})
        self.assertEqual(page.json()["count"], 1)
        self.assertEqual(page.json()["results"][0]["email"], self.customer.email)
        self.assertEqual(self.client.get("/api/users/customer/", {"search": "operator"}).json()["count"], 0)

    def test_backoffice_routes_require_administrator_role(self):
        """Guests receive 401 and customers receive 403 on every operational collection."""
        for path in ("dashboard", "inventory", "orders", "payments", "receipts"):
            with self.subTest(path=path):
                self.client.force_authenticate(None)
                self.assertEqual(self.client.get(f"/api/admin/{path}/").status_code, 401)
                self.client.force_authenticate(self.customer)
                self.assertEqual(self.client.get(f"/api/admin/{path}/").status_code, 403)

    def test_operational_lists_search_and_exclude_carts(self):
        """Stock search includes live holds, orders exclude carts, and payments support outcome search."""
        self.client.force_authenticate(self.admin)
        stock = self.client.get("/api/admin/inventory/", {"search": "HOME-M"}).json()["results"][0]
        self.assertEqual((stock["quantity"], stock["reserved"], stock["available"]), (5, 2, 3))
        orders = self.client.get("/api/admin/orders/", {"search": "buyer"}).json()
        self.assertEqual(orders["count"], 1)
        self.assertEqual(orders["results"][0]["id"], str(self.order.pk))
        payments = self.client.get("/api/admin/payments/", {"search": "declined"}).json()
        self.assertEqual(payments["count"], 1)
        self.assertEqual(payments["results"][0]["outcome"], "declined")

    def test_dashboard_metrics_use_confirmed_amounts_and_live_availability(self):
        """Only approved payments and unexpired holds affect their respective KPIs."""
        self.client.force_authenticate(self.admin)
        response = self.client.get("/api/admin/dashboard/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.json()
        self.assertEqual((data["products"], data["variants"], data["customers"]), (1, 1, 1))
        self.assertEqual((data["orders"], data["paid_orders"], data["available_units"]), (1, 1, 3))
        self.assertEqual(data["low_stock_variants"], 1)
        self.assertEqual(data["simulated_revenue"][0]["amount"], "20.00")
        self.assertEqual(len(data["order_activity"]), 7)


    def test_operational_filters_apply_before_pagination(self):
        """Restrict dashboards to the selected status before counting and paging."""
        self.client.force_authenticate(self.admin)
        for endpoint, query, count in (
            ("orders", {"state": "paid"}, 1),
            ("orders", {"state": "pending"}, 0),
            ("payments", {"outcome": "approved"}, 1),
            ("inventory", {"stock_status": "low"}, 1),
            ("inventory", {"stock_status": "out"}, 0),
        ):
            with self.subTest(endpoint=endpoint, query=query):
                response = self.client.get(f"/api/admin/{endpoint}/", {**query, "page": 1})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["count"], count)
        self.assertEqual(
            self.client.get("/api/users/customer/", {"is_active": "false"}).json()["count"], 0,
        )