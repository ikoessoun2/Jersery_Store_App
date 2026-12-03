"""API regressions and write-permission acceptance tests for the catalog."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.inventory.models import Inventory

from .models import Category, Product, ProductVariant, Size


User = get_user_model()


class CatalogAdministratorTestCase(APITestCase):
    """Provide administrator writes and anonymous reads for catalog behavior tests.

    These tests isolate business behavior from authentication. The separate
    catalog permission matrix exercises the same routes using real login cookies.
    """

    @classmethod
    def setUpTestData(cls):
        """Create the administrator account shared by the behavior tests."""
        cls.administrator = User.objects.create_user(
            email="catalog-admin@example.test", phone_number="+233241234550",
            role=User.Role.ADMINISTRATOR,
        )

    @property
    def admin_client(self):
        """Authenticate the write client without modifying the anonymous read client."""
        if not hasattr(self, "_admin_client"):
            self._admin_client = APIClient(raise_request_exception=False)
            self._admin_client.force_authenticate(user=self.administrator)
        return self._admin_client


class CategoryManagementTests(CatalogAdministratorTestCase):
    def setUp(self):
        self.list_url = reverse('category-list')

        self.category = Category.objects.create(
            name="Test Category", 
            description="A test category."
        )

        self.detail_url = reverse(
            'category-detail',
            kwargs={'pk': self.category.id}
        )

    def test_list_categories(self):
        # Arrange
        Category.objects.create(
            name="Another Category",
            description="Another test category."
        )

        # Act
        response = self.client.get(self.list_url)

        # Assert
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    # RETRIEVE CATEGORY
    def test_retrieve_category(self):

        # Arrange
        expected_name = self.category.name

        # Act
        response  = self.client.get(self.detail_url)
    
        # Assert
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], expected_name)

    def test_retrieve_nonexistent_category(self):
        # Arrange
        non_existent_id = 999
        url = reverse(
            'category-detail',
            kwargs={'pk': non_existent_id}
            )

        # Act
        response = self.client.get(url)

        # Assert
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # CREATE CATEGORY
    def test_create_category(self):
        # Arrange
        data = {
            "name": "Furniture",
            "description": "Furniture products."
        }

        # Act
        response = self.admin_client.post(
            self.list_url,
            data,
            format='json'
        )

        # Assert
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], data['name'])
        self.assertTrue(Category.objects.filter(name=data['name']).exists())

    def test_create_category_with_existing_name(self):
        # Arrange
        data = {
            "name": self.category.name,  # Using the name of the existing category
            "description": "Duplicate category."
        }

        # Act
        response = self.admin_client.post(
            self.list_url,
            data,
            format='json'
        )

        # Assert
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    # UPDATE CATEGORY
    def test_update_category(self):
        # Arrange
        data = {
            "name": "Updated Category",
            "description": "Updated description."
        }

        # Act
        response = self.admin_client.put(
            self.detail_url,
            data,
            format='json'
        )

        # Assert
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.category.refresh_from_db()

        self.assertEqual(self.category.name, data['name'])
        self.assertEqual(self.category.description, data['description'])

    def test_update_nonexistent_category(self):
        # Arrange
        non_existent_id = 999
        url = reverse(
            'category-detail',
            kwargs={'pk': non_existent_id}
        )
        data = {
            "name": "Nonexistent Category",
            "description": "This category does not exist."
        }

        # Act
        response = self.admin_client.put(
            url,
            data,
            format='json'
        )

        # Assert
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # DELETE CATEGORY
    def test_delete_category(self):
        # Act
        response = self.admin_client.delete(self.detail_url)

        # Assert
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(Category.objects.filter(id=self.category.id).exists())
        self.category.refresh_from_db()
        self.assertTrue(self.category.deleted)

class ProductManagementTests(CatalogAdministratorTestCase):
    def setUp(self):
        self.category = Category.objects.create(
            name="Test Category", 
            description="A test category."
        )
        self.category_url = reverse('category-detail', kwargs={'pk': self.category.id})

        self.product = Product.objects.create(
            category=self.category,
            name="Test Product",
            description="A test product."
        )
        self.product_list_url = reverse('product-list')
        self.product_detail_url = reverse('product-detail', kwargs={'pk': self.product.id})


    def test_list_products(self):
        # Arrange
        Product.objects.create(
            category=self.category,
            name="Another Product",
            description="Another test product."
        )

        # Act
        response = self.client.get(self.product_list_url)

        # Assert
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)


    def test_retrieve_product(self):
        # Arrange
        expected_name = self.product.name

        # Act
        response  = self.client.get(self.product_detail_url)
    
        # Assert
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], expected_name)

    def test_retrieve_nonexistent_product(self):
        # Arrange
        non_existent_id = 999
        url = reverse(
            'product-detail',
            kwargs={'pk': non_existent_id}
            )

        # Act
        response = self.client.get(url)

        # Assert
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_create_product(self):
        # Arrange
        data = {
            "category": self.category.id,
            "name": "New Product",
            "description": "A new test product."
        }

        # Act
        response = self.admin_client.post(
            self.product_list_url,
            data,
            format='json'
        )

        # Assert
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], data['name'])
        self.assertTrue(Product.objects.filter(name=data['name']).exists())

    def test_create_product_with_nonexistent_category(self):
        # Arrange
        non_existent_category_id = 999
        data = {
            "category": non_existent_category_id,
            "name": "Product with Nonexistent Category",
            "description": "This product has a category that does not exist."
        }

        # Act
        response = self.admin_client.post(
            self.product_list_url,
            data,
            format='json'
        )

        # Assert
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_product(self):
        # Arrange
        data = {
            "name": "Updated Product",
            "description": "Updated product description."
        }

        # Act
        response = self.admin_client.patch(
            self.product_detail_url,
            data,
            format='json'
        )

        # Assert
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.product.refresh_from_db()

        self.assertEqual(self.product.name, data['name'])
        self.assertEqual(self.product.description, data['description'])

    def test_update_nonexistent_product(self):
        # Arrange
        non_existent_id = 999
        url = reverse(
            'product-detail',
            kwargs={'pk': non_existent_id}
        )
        data = {
            "name": "Nonexistent Product",
            "description": "This product does not exist."
        }

        # Act
        response = self.admin_client.patch(
            url,
            data,
            format='json'
        )

        # Assert
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_product(self):
        # Act
        response = self.admin_client.delete(self.product_detail_url)

        # Assert
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(Product.objects.filter(id=self.product.id).exists())
        self.product.refresh_from_db()
        self.assertTrue(self.product.deleted)


class SizeManagementTests(CatalogAdministratorTestCase):

    def setUp(self):
        self.size = Size.objects.create(name="Large")

        self.size_list_url = reverse('size-list')
        self.size_detail_url = reverse(
            'size-detail',
            kwargs={'pk': self.size.id}
        )

    # -------------------------
    # GET TESTS
    # -------------------------

    def test_get_all_sizes(self):
        response = self.client.get(self.size_list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], "Large")

    def test_get_size_by_id(self):
        response = self.client.get(self.size_detail_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], self.size.id)
        self.assertEqual(response.data['name'], "Large")

    # -------------------------
    # POST TESTS
    # -------------------------

    def test_create_size(self):
        data = {
            "name": "Medium"
        }

        response = self.admin_client.post(
            self.size_list_url,
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], "Medium")
        self.assertTrue(
            Size.objects.filter(name="Medium").exists()
        )

    def test_create_size_with_duplicate_name(self):
        data = {
            "name": "Large"
        }

        response = self.admin_client.post(
            self.size_list_url,
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_size_with_empty_name(self):
        data = {
            "name": "   "
        }

        response = self.admin_client.post(
            self.size_list_url,
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # -------------------------
    # PUT TESTS
    # -------------------------

    def test_update_size(self):
        data = {
            "name": "Extra Large"
        }

        response = self.admin_client.put(
            self.size_detail_url,
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], "Extra Large")

        self.size.refresh_from_db()
        self.assertEqual(self.size.name, "Extra Large")

    # -------------------------
    # PATCH TESTS
    # -------------------------

    def test_partial_update_size(self):
        data = {
            "name": "Small"
        }

        response = self.admin_client.patch(
            self.size_detail_url,
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], "Small")

        self.size.refresh_from_db()
        self.assertEqual(self.size.name, "Small")

class CatalogWritePermissionTests(APITestCase):
    """Exercise each mounted catalog mutation with guest, customer, and administrator sessions."""

    password = "Catalog-permission-31!June"

    @classmethod
    def setUpTestData(cls):
        """Prepare valid targets and relationships without blocking any intended deletes."""
        cls.administrator = cls.create_account("admin", "+233241234521", User.Role.ADMINISTRATOR)
        cls.customer = cls.create_account("customer", "+233241234522", User.Role.CUSTOMER)
        cls.category = Category.objects.create(name="Standalone")
        parent = Category.objects.create(name="Jerseys")
        cls.product = Product.objects.create(category=parent, name="Home", description="Blue")
        other = Product.objects.create(category=parent, name="Away", description="White")
        cls.size = Size.objects.create(name="Unused")
        variant_size = Size.objects.create(name="Medium")
        cls.variant = ProductVariant.objects.create(
            product=other, size=variant_size, sku="AWAY-M", price="49.00",
        )
        cls.product_payload = {"category": parent.pk, "name": "New home", "description": "New"}
        cls.variant_payload = {
            "product": other.pk, "size": cls.size.pk, "sku": "NEW-SKU", "price": "50.00",
        }

    @classmethod
    def create_account(cls, name, phone, role):
        """Create a verified account with role-specific permissions and a usable password."""
        return User.objects.create_user(
            email=f"{name}@example.test", phone_number=phone,
            password=cls.password, role=role, email_is_verified=True,
        )

    def signed_in_client(self, account):
        """Return an HTTP client authenticated by the normal cookie login flow."""
        client = APIClient(raise_request_exception=False)
        response = client.post(
            "/login/", {"email": account.email, "password": self.password}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", client.cookies)
        return client

    def writes(self):
        """Yield the same valid requests and success statuses for all three caller types.

        The table follows mounted methods. Size deletion and some variant
        methods also have implementation gaps that the administrator run exposes.
        """
        for resource, target, payload, can_replace in (
            ("categories", self.category, {"name": "New category", "description": "Updated"}, True),
            ("products", self.product, self.product_payload, False),
            ("sizes", self.size, {"name": "New size"}, True),
            ("product-variants", self.variant, self.variant_payload, True),
        ):
            collection = f"/api/{resource}/"
            detail = f"{collection}{target.pk}/"
            yield "post", collection, payload, status.HTTP_201_CREATED
            if can_replace:
                yield "put", detail, payload, status.HTTP_200_OK
            yield "patch", detail, payload, status.HTTP_200_OK
            yield "delete", detail, {}, status.HTTP_204_NO_CONTENT

    def catalog_snapshot(self):
        """Return persisted catalog rows for detecting writes or deletes after a request."""
        return [
            list(model.objects.order_by("pk").values())
            for model in (Category, Product, Size, ProductVariant)
        ]

    def assert_catalog_writes(self, client, denial=None):
        """Evaluate each request on the same fixtures and roll back its changes."""
        for action, url, payload, success in self.writes():
            with self.subTest(action=action, url=url), transaction.atomic():
                before = self.catalog_snapshot()
                response = getattr(client, action)(url, payload, format="json")
                after = self.catalog_snapshot()
                # Keep each case independent even when the current endpoint permits a write.
                transaction.set_rollback(True)
                if denial is None:
                    self.assertEqual(response.status_code, success)
                    self.assertNotEqual(after, before)
                else:
                    self.assertEqual(after, before)
                    self.assertEqual(response.status_code, denial)

    def test_W3_04_administrator_can_write_catalog(self):
        """W3-04. Administrator mutations return success and persist a catalog change."""
        self.assert_catalog_writes(self.signed_in_client(self.administrator))

    def test_W3_04_guest_cannot_write_catalog(self):
        """W3-04. Anonymous catalog mutations return 401 and leave the catalog unchanged."""
        self.assert_catalog_writes(
            APIClient(raise_request_exception=False), status.HTTP_401_UNAUTHORIZED
        )

    def test_W3_04_customer_cannot_write_catalog(self):
        """W3-04. Authenticated customer mutations return 403 without changing catalog data."""
        self.assert_catalog_writes(
            self.signed_in_client(self.customer), status.HTTP_403_FORBIDDEN
        )


class CatalogAcceptanceTests(CatalogAdministratorTestCase):
    """Specify catalog behavior for developer-plan cases W4-01 through W4-06."""

    @classmethod
    def setUpTestData(cls):
        """Create distinct catalog relationships so delete and conflict tests isolate one rule."""
        super().setUpTestData()
        cls.category = Category.objects.create(name="Jerseys", description="Match kits")
        cls.empty_category = Category.objects.create(name="Accessories", description="Extras")
        cls.product = Product.objects.create(
            category=cls.category, name="Home shirt", description="Blue shirt",
        )
        cls.other_product = Product.objects.create(
            category=cls.category, name="Away shirt", description="White shirt",
        )
        cls.size = Size.objects.create(name="Medium")
        cls.unused_size = Size.objects.create(name="Large")
        cls.variant = ProductVariant.objects.create(
            product=cls.other_product, size=cls.size, sku="AWAY-M", price=Decimal("45.00"),
        )

    def setUp(self):
        """Assert the status returned to public clients even when a view raises."""
        self.client.raise_request_exception = False

    def variant_payload(self):
        """Return a valid payload whose SKU and product-size pair are available."""
        return {
            "product": self.product.pk, "size": self.size.pk,
            "sku": "HOME-M", "price": "49.90",
        }

    def assert_variant_fields(self, data, variant):
        """Verify the API exposes variant identity and decimal price using the stored row."""
        self.assertEqual(data["id"], variant.pk)
        self.assertEqual(data["product"], variant.product_id)
        self.assertEqual(data["size"], variant.size_id)
        self.assertEqual(data["sku"], variant.sku)
        self.assertEqual(Decimal(data["price"]), variant.price)

    def assert_soft_delete(self, collection, instance):
        """Require a successful delete to preserve the flagged row and hide it from public reads."""
        detail = f"{collection}{instance.pk}/"
        self.assertEqual(self.admin_client.delete(detail).status_code, status.HTTP_204_NO_CONTENT)
        instance.refresh_from_db()
        self.assertTrue(instance.deleted)
        self.assertEqual(self.client.get(detail).status_code, status.HTTP_404_NOT_FOUND)
        listing = self.client.get(collection)
        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertNotIn(instance.pk, [row["id"] for row in listing.data])

    def test_W4_01_category_patch_preserves_omitted_fields(self):
        """W4-01. Patch a name without clearing the omitted category description."""
        url = f"/api/categories/{self.empty_category.pk}/"
        with transaction.atomic():
            response = self.admin_client.patch(url, {"name": "New accessories"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.empty_category.refresh_from_db()
        self.assertEqual(self.empty_category.name, "New accessories")
        self.assertEqual(self.empty_category.description, "Extras")

    def test_W4_01_category_delete_preserves_referenced_category(self):
        """W4-01. Reject deletion of a category with products and retain the relationship."""
        response = self.admin_client.delete(f"/api/categories/{self.category.pk}/")
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.category.refresh_from_db()
        self.product.refresh_from_db()
        self.assertFalse(self.category.deleted)
        self.assertEqual(self.product.category_id, self.category.pk)

    def test_W4_01_category_delete_hides_soft_deleted_row(self):
        """W4-01. Preserve an unused category row while excluding it from anonymous reads."""
        self.assert_soft_delete("/api/categories/", self.empty_category)

    def test_W4_02_product_patch_preserves_omitted_fields(self):
        """W4-02. Patch a product name while preserving its category and description."""
        response = self.admin_client.patch(
            f"/api/products/{self.product.pk}/", {"name": "Home 2026"}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertEqual(self.product.name, "Home 2026")
        self.assertEqual(self.product.category_id, self.category.pk)
        self.assertEqual(self.product.description, "Blue shirt")

    def test_W4_02_product_delete_hides_soft_deleted_row(self):
        """W4-02. Preserve the deleted product in storage and omit it from public reads."""
        self.assert_soft_delete("/api/products/", self.product)

    def test_W4_03_delete_unused_size(self):
        """W4-03. An administrator can remove an unused size with HTTP 204."""
        response = self.admin_client.delete(f"/api/sizes/{self.unused_size.pk}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Size.objects.filter(pk=self.unused_size.pk).exists())

    def test_W4_03_referenced_size_returns_conflict(self):
        """W4-03. A variant reference prevents deletion and leaves both records intact."""
        response = self.admin_client.delete(f"/api/sizes/{self.size.pk}/")
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(Size.objects.filter(pk=self.size.pk).exists())
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.size_id, self.size.pk)

    def test_W4_04_create_variant_with_catalog_fields(self):
        """W4-04. Create a variant with the submitted product, size, SKU and price."""
        payload = self.variant_payload()
        response = self.admin_client.post("/api/product-variants/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        variant = ProductVariant.objects.get(sku=payload["sku"])
        self.assertEqual((variant.product_id, variant.size_id), (self.product.pk, self.size.pk))
        self.assertEqual(variant.price, Decimal(payload["price"]))
        self.assert_variant_fields(response.data, variant)

    def test_W4_04_read_variant_fields(self):
        """W4-04. List and retrieve the stored variant using its catalog fields."""
        for url, is_list in (
            ("/api/product-variants/", True),
            (f"/api/product-variants/{self.variant.pk}/", False),
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                data = response.data[0] if is_list else response.data
                self.assert_variant_fields(data, self.variant)

    def test_W4_04_replace_variant(self):
        """W4-04. PUT persists and returns all replacement variant fields."""
        payload = self.variant_payload()
        response = self.admin_client.put(
            f"/api/product-variants/{self.variant.pk}/", payload, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.product_id, payload["product"])
        self.assertEqual(self.variant.size_id, payload["size"])
        self.assertEqual(self.variant.sku, payload["sku"])
        self.assertEqual(self.variant.price, Decimal(payload["price"]))
        self.assert_variant_fields(response.data, self.variant)

    def test_W4_04_patch_variant_preserves_omitted_fields(self):
        """W4-04. PATCH updates the price independently of the SKU and relationships."""
        response = self.admin_client.patch(
            f"/api/product-variants/{self.variant.pk}/", {"price": "42.50"}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.price, Decimal("42.50"))
        self.assertEqual(self.variant.sku, "AWAY-M")
        self.assertEqual(self.variant.product_id, self.other_product.pk)
        self.assertEqual(self.variant.size_id, self.size.pk)
        self.assert_variant_fields(response.data, self.variant)

    def test_W4_04_missing_variant_returns_404(self):
        """W4-04. Unknown variant IDs return 404 for detail, update, and delete requests."""
        url = "/api/product-variants/0/"
        for action, payload in (
            ("get", {}), ("put", self.variant_payload()),
            ("patch", {"price": "40.00"}), ("delete", {}),
        ):
            with self.subTest(action=action):
                response = getattr(self.admin_client, action)(url, payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_W4_04_delete_unreferenced_variant(self):
        """W4-04. An administrator can remove a variant without inventory."""
        response = self.admin_client.delete(f"/api/product-variants/{self.variant.pk}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(ProductVariant.objects.filter(pk=self.variant.pk).exists())

    def test_W4_04_inventory_protects_variant(self):
        """W4-04. An inventory reference causes 409 and preserves stock and variant rows."""
        inventory = Inventory.objects.create(variant=self.variant, quantity=5)
        response = self.admin_client.delete(f"/api/product-variants/{self.variant.pk}/")
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        inventory.refresh_from_db()
        self.assertEqual(inventory.quantity, 5)
        self.assertEqual(inventory.variant_id, self.variant.pk)
        self.assertTrue(ProductVariant.objects.filter(pk=self.variant.pk).exists())

    def test_W4_05_variant_creation_rejects_bad_references_and_duplicates(self):
        """W4-05. Reject bad references with 400 and uniqueness conflicts with 409."""
        original = list(ProductVariant.objects.order_by("pk").values())
        for change, expected in (
            ({"product": 0}, status.HTTP_400_BAD_REQUEST),
            ({"size": 0}, status.HTTP_400_BAD_REQUEST),
            ({"sku": self.variant.sku}, status.HTTP_409_CONFLICT),
            ({"product": self.variant.product_id}, status.HTTP_409_CONFLICT),
        ):
            with self.subTest(change=change):
                response = self.admin_client.post(
                    "/api/product-variants/", {**self.variant_payload(), **change}, format="json",
                )
                self.assertEqual(list(ProductVariant.objects.order_by("pk").values()), original)
                self.assertEqual(response.status_code, expected)

    def test_W4_05_variant_update_rejects_bad_references_and_duplicates(self):
        """W4-05. Rejected PATCH requests preserve the whole original variant."""
        conflicting = ProductVariant.objects.create(
            product=self.product, size=self.size, sku="HOME-M", price="49.90",
        )
        original = list(ProductVariant.objects.order_by("pk").values())
        for change, expected in (
            ({"product": 0}, status.HTTP_400_BAD_REQUEST),
            ({"size": 0}, status.HTTP_400_BAD_REQUEST),
            ({"sku": conflicting.sku}, status.HTTP_409_CONFLICT),
            ({"product": conflicting.product_id}, status.HTTP_409_CONFLICT),
        ):
            with self.subTest(change=change):
                response = self.admin_client.patch(
                    f"/api/product-variants/{self.variant.pk}/",
                    {"price": "39.95", **change}, format="json",
                )
                self.assertEqual(list(ProductVariant.objects.order_by("pk").values()), original)
                self.assertEqual(response.status_code, expected)

    def test_W4_06_all_roles_see_same_public_lists_and_details(self):
        """W4-06. All three roles can browse each resource and receive the same public data."""
        customer = User.objects.create_user(
            email="catalog-customer@example.test", phone_number="+233241234551",
        )
        customer_client = APIClient(raise_request_exception=False)
        customer_client.force_authenticate(user=customer)
        for resource, item in (
            ("categories", self.category), ("products", self.product),
            ("sizes", self.size), ("product-variants", self.variant),
        ):
            for suffix in ("", f"{item.pk}/"):
                with self.subTest(resource=resource, suffix=suffix):
                    url = f"/api/{resource}/{suffix}"
                    guest = self.client.get(url)
                    self.assertEqual(guest.status_code, status.HTTP_200_OK)
                    for client in (customer_client, self.admin_client):
                        response = client.get(url)
                        self.assertEqual(response.status_code, status.HTTP_200_OK)
                        self.assertEqual(response.data, guest.data)

    def test_W4_06_variants_of_deleted_products_are_hidden(self):
        """W4-06. A soft-deleted product's variant is absent from public list and detail."""
        self.other_product.deleted = True
        self.other_product.save(update_fields=["deleted"])
        collection = "/api/product-variants/"
        for suffix, expected in (("", status.HTTP_200_OK), (f"{self.variant.pk}/", status.HTTP_404_NOT_FOUND)):
            with self.subTest(suffix=suffix):
                response = self.client.get(f"{collection}{suffix}")
                self.assertEqual(response.status_code, expected)
                if not suffix:
                    self.assertNotIn(self.variant.pk, [row["id"] for row in response.data])
