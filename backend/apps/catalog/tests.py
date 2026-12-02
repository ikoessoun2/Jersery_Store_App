"""API regressions and write-permission acceptance tests for the catalog."""

from django.contrib.auth import get_user_model
from django.db import transaction
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from .models import Category, Product, ProductVariant, Size


User = get_user_model()


class CategoryManagementTests(APITestCase):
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
        response = self.client.post(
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
        response = self.client.post(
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
        response = self.client.put(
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
        response = self.client.put(
            url,
            data,
            format='json'
        )

        # Assert
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # DELETE CATEGORY
    def test_delete_category(self):
        # Act
        response = self.client.delete(self.detail_url)

        # Assert
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(Category.objects.filter(id=self.category.id).exists())
        self.category.refresh_from_db()
        self.assertTrue(self.category.deleted)

class ProductManagementTests(APITestCase):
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
        response = self.client.post(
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
        response = self.client.post(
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
        response = self.client.patch(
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
        response = self.client.patch(
            url,
            data,
            format='json'
        )

        # Assert
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_product(self):
        # Act
        response = self.client.delete(self.product_detail_url)

        # Assert
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(Product.objects.filter(id=self.product.id).exists())
        self.product.refresh_from_db()
        self.assertTrue(self.product.deleted)


class SizeManagementTests(APITestCase):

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

        response = self.client.post(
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

        response = self.client.post(
            self.size_list_url,
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_size_with_empty_name(self):
        data = {
            "name": "   "
        }

        response = self.client.post(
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

        response = self.client.put(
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

        response = self.client.patch(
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
