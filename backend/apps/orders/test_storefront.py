"""Verify storefront handoff routes with customer and administrator boundaries."""

from io import BytesIO
from tempfile import TemporaryDirectory

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APIClient, APITestCase

from apps.catalog.models import Category, Product
from apps.orders.models import Order
from apps.users.models import User


class StorefrontApiTests(APITestCase):
    """Exercise the API contracts a storefront integration depends on."""

    @classmethod
    def setUpTestData(cls):
        """Create an administrator and two verified customers."""
        cls.staff, cls.buyer, cls.other = [
            User.objects.create_user(
                email=f"storefront-{index}@example.test", password="Sample-test-password-859!",
                phone_number=f"+23324123518{index}", email_is_verified=True, role=role,
            )
            for index, role in enumerate([User.Role.ADMINISTRATOR, User.Role.CUSTOMER, User.Role.CUSTOMER])
        ]
        cls.product = Product.objects.create(category=Category.objects.create(name="Kits"), name="Training jersey")

    @override_settings(MAILERS={"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}})
    def test_public_registration_creates_unverified_customer_and_queues_email(self):
        """Reject missing CSRF, ignore supplied privileges, and return a uniform acknowledgement."""
        browser = APIClient(enforce_csrf_checks=True)
        details = {
            "email": "new-shopper@example.test", "first_name": "Casey", "last_name": "Shopper",
            "phone_number": "+233241235185", "password": "Stadium-test-password-827!",
            "role": "ADMINISTRATOR", "is_superuser": True,
        }
        path = "/api/users/register/"
        self.assertEqual(browser.post(path, details).status_code, 403)
        csrf = browser.get("/api/csrf/").json()["csrf_token"]
        with self.captureOnCommitCallbacks(execute=True):
            created = browser.post(path, details, format="json", HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(created.status_code, 202)
        repeated = browser.post(path, details, format="json", HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(repeated.json(), created.json())
        shopper = User.objects.get(email=details["email"])
        self.assertEqual(shopper.role, User.Role.CUSTOMER)
        self.assertFalse(shopper.is_staff or shopper.is_superuser or shopper.email_is_verified)
        self.assertEqual(mail.outbox[-1].to, [shopper.email])
        self.assertEqual(len(mail.outbox), 1)

    def test_order_history_lists_only_owned_non_cart_orders(self):
        """Paginate the customer's orders and keep carts and other customers private."""
        Order.objects.create(customer=self.buyer)
        Order.objects.create(customer=self.other, state=Order.State.PAID)
        paid = Order.objects.create(customer=self.buyer, state=Order.State.PAID)
        Order.objects.create(customer=self.buyer, state=Order.State.CANCELLED)
        self.client.force_authenticate(self.buyer)
        result = self.client.get("/api/orders/?state=paid&page_size=1")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["count"], 1)
        self.assertEqual(result.json()["results"][0]["id"], str(paid.pk))
        self.assertEqual(self.client.get("/api/orders/").json()["count"], 2)

    def test_product_photos_are_uploaded_by_staff_and_visible_on_public_product(self):
        """Expose a primary image and gallery without granting shoppers write access."""
        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            buffer = BytesIO()
            Image.new("RGB", (16, 16), "green").save(buffer, format="PNG")
            image = SimpleUploadedFile("shirt.png", buffer.getvalue(), content_type="image/png")
            payload = {"product": self.product.pk, "image": image, "is_primary": True, "alt_text": "Green jersey"}
            self.client.force_authenticate(self.buyer)
            self.assertEqual(self.client.post("/api/product-images/", payload, format="multipart").status_code, 403)
            image.seek(0)
            self.client.force_authenticate(self.staff)
            uploaded = self.client.post("/api/product-images/", payload, format="multipart")
            self.assertEqual(uploaded.status_code, 201, uploaded.content)
            second = self.client.post("/api/product-images/", {
                "product": self.product.pk,
                "image": SimpleUploadedFile("back.png", buffer.getvalue(), content_type="image/png"),
                "alt_text": "Back of the jersey",
            }, format="multipart")
            self.assertEqual(second.status_code, 201)
            primary = self.client.patch(
                f"/api/product-images/{second.json()['id']}/", {"is_primary": True}, format="json",
            )
            self.assertEqual(primary.status_code, 200, primary.content)
            self.client.force_authenticate(None)
            detail = self.client.get(f"/api/products/{self.product.pk}/").json()
            self.assertEqual(detail["primary_image"]["id"], second.json()["id"])
            self.assertEqual(detail["images"][0]["alt_text"], "Green jersey")
            self.assertEqual(sum(image["is_primary"] for image in detail["images"]), 1)
