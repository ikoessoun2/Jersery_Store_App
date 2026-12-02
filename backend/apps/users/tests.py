from unittest.mock import patch
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework import status
from .models import User
from .exceptions import UserCreationError
from .service import UserService
# Create your tests here.

class AdministratorTests(APITestCase):
    """
    TESTS FOR ADMIN USER ACTIONS
    """
    @classmethod
    def setUpTestData(cls):
        """
        Create an existing administrator for the test class.

        This account acts as the authenticated administrator performing
        administrator management operations.
        """

        cls.existing_admin = User.objects.create_user(
            email="existingadmin@example.com",
            phone_number="+233241234500",
            first_name="Existing",
            last_name="Administrator",
            password="ExistingAdminPassword123!",
            role=User.Role.ADMINISTRATOR,
            email_is_verified=True,
            is_active=True,
            is_staff=False,
            is_superuser=False,
        )

    def setUp(self):
        """
        Authenticate the API test client as the existing administrator.

        force_authenticate bypasses the authentication mechanism and
        allows these tests to focus on authorization and endpoint logic.
        """

        self.client.force_authenticate(user=self.existing_admin)


    def test_ADM_001_create_administrator_with_valid_details(self):
        """
        ADM-001:
        Create an administrator with valid details.
        Expected: 201 Created
        """

        payload = {
            "email": "admin@example.com",
            "phone_number": "+233241234567",
            "first_name": "John",
            "last_name": "Doe",
            "password": "StrongPassword123!"
        }

        response = self.client.post("/api/users/admin/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email=payload["email"]).exists())

    def test_ADM_002_create_administrator_with_invalid_details(self):

        """
        ADM-002:
        Attempt to create an administrator using invalid field values.
        Expected: 400 Bad Request
        """

        invalid_cases = {
            "email": "not-an-email",
            "phone_number": "invalid-phone",
            "first_name": "",
            "last_name": "",
            "password": "123",
        }

        for field, invalid_value in invalid_cases.items():
            with self.subTest(field=field):
                payload = {
                    "email": "admin@example.com",
                    "phone_number": "+233241234567",
                    "first_name": "John",
                    "last_name": "Doe",
                    "password": "StrongPassword123!"
                }

                payload[field] = invalid_value

                response = self.client.post(
                    "/api/users/admin/",
                    payload,
                    format="json"
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                    msg=f"Expected {field} to be rejected."
                )

    def test_ADM_003_create_administrator_with_missing_details(self):
        """
        ADM-003:
        Attempt to create an administrator without required fields.
        Expected: 400 Bad Request
        """

        required_fields = [
            "email",
            "phone_number",
            "first_name",
            "last_name",
            "password",
        ]

        for field in required_fields:
            with self.subTest(field=field):
                payload = {
                    "email": "admin@example.com",
                    "phone_number": "+233241234567",
                    "first_name": "John",
                    "last_name": "Doe",
                    "password": "StrongPassword123!"
                }

                payload.pop(field)

                response = self.client.post(
                    "/api/users/admin/",
                    payload,
                    format="json"
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                    msg=f"Expected missing {field} to be rejected."
                )

    def test_ADM_004_create_administrator_with_existing_email(self):
        """
        ADM-004:
        Attempt to create an administrator using an email
        address that already exists.
        Expected: 409 Conflict
        """

        # Arrange: Create an existing administrator
        existing_admin = User.objects.create_user(
            email="admin@example.com",
            phone_number="+233241234567",
            first_name="John",
            last_name="Doe",
            password="StrongPassword123!",
        )

        payload = {
            "email": existing_admin.email,
            "phone_number": "+233241234568",
            "first_name": "Jane",
            "last_name": "Smith",
            "password": "AnotherStrongPassword123!",
        }

        # Act
        response = self.client.post(
            "/api/users/admin/",
            payload,
            format="json"
        )

        # Assert
        self.assertEqual(
            response.status_code,
            status.HTTP_409_CONFLICT
        )

        self.assertEqual(
            User.objects.filter(email="admin@example.com").count(),
            1
        )


    def test_ADM_005_administrator_creation_failure_returns_500(self):
        """
        ADM-005:
        Simulate an internal administrator creation failure.
        Expected: 500 Internal Server Error.
        """

        payload = {
            "email": "newadmin@example.com",
            "phone_number": "+233241234568",
            "first_name": "Jane",
            "last_name": "Smith",
            "password": "StrongPassword123!",
        }

        with patch.object(
            UserService,
            "create_admin",
            side_effect=UserCreationError("Database unavailable.")
        ):
            response = self.client.post(
                "/api/users/admin/",
                payload,
                format="json"
            )

        self.assertEqual(
            response.status_code,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        )

        self.assertEqual(
            response.data,
            {"detail": "Administrator creation failed."}
        )