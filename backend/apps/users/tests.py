"""API tests for administrator creation and weekly account management."""

from io import StringIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.core import mail
from django.core.management import call_command
from django.core.management.base import CommandError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from .models import User
from .exceptions import UserCreationError
from .service import UserService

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


class UserManagementTests(APITestCase):
    """Exercise weekly acceptance cases W1-02 through W1-07 through the API.

    The managing administrator and the account under test use separate cookie
    jars so deactivation checks exercise the target's pre-existing session.
    """

    admin_url = "/api/users/admin/"
    customer_url = "/api/users/customer/"
    password = "WeeklyUserManagement123!"
    contact_fields = ("email", "first_name", "last_name", "phone_number")

    @classmethod
    def setUpTestData(cls):
        """Create a managing administrator and one target account per role.

        The distinct roles and contact values make cross-role lookups and uniqueness conflicts observable.
        """
        cls.actor = cls.create_account(
            "manager@example.com", "+233241234501", User.Role.ADMINISTRATOR
        )
        cls.administrator = cls.create_account(
            "admin@example.com", "+233241234502", User.Role.ADMINISTRATOR
        )
        cls.customer = cls.create_account(
            "customer@example.com", "+233241234503", User.Role.CUSTOMER
        )

    @classmethod
    def create_account(cls, email, phone_number, role):
        """Persist a verified fixture with the supplied email, phone number, and role.

        Return the account with a hashed password so it can log in through the real endpoint.
        """
        return User.objects.create_user(
            email=email,
            phone_number=phone_number,
            first_name="Existing",
            last_name="Account",
            password=cls.password,
            role=role,
            email_is_verified=True,
        )

    def setUp(self):
        """Log the managing administrator in before each test so API calls use the normal cookie authentication path."""
        self.login(self.client, self.actor)

    def login(self, client, account):
        """Log the supplied account into an isolated API client using its fixture password.

        Assert success and both cookies before any management or session assertions run.
        """
        response = client.post(
            "/login/",
            {"email": account.email, "password": self.password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", client.cookies)
        self.assertIn("refresh_token", client.cookies)

    def assert_account_response(self, data, account):
        """Compare a serialized account with its persisted identity, role, and contact details.

        Fail if the response includes a password or either session token.
        """
        self.assertEqual(data["id"], account.pk)
        self.assertEqual(data["role"], account.role)
        for field in self.contact_fields:
            self.assertEqual(data[field], getattr(account, field))
        for field in ("password", "access_token", "refresh_token"):
            self.assertNotIn(field, data)

    def assert_account_list(self, url, accounts):
        """Fetch a role-specific collection and compare membership with the expected accounts.

        Accept a plain list or a paginated results list and validate every returned account.
        """
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        rows = response.data
        if isinstance(rows, dict) and "results" in rows:
            rows = rows["results"]
        self.assertIsInstance(rows, list)
        self.assertCountEqual([row["id"] for row in rows], [a.pk for a in accounts])
        by_id = {row["id"]: row for row in rows}
        for account in accounts:
            self.assert_account_response(by_id[account.pk], account)

    def assert_account_detail(self, url, account):
        """Fetch the account through the supplied collection's detail URL.

        Require HTTP 200 and verify that the response identifies exactly the requested account.
        """
        response = self.client.get(f"{url}{account.pk}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assert_account_response(response.data, account)

    def assert_contact_update(self, url, account):
        """Patch valid contact details and verify both the response and the stored account.

        The account's password hash and role must survive a contact-only update.
        """
        payload = {
            "email": "updated@example.com",
            "first_name": "Updated",
            "last_name": "Contact",
            "phone_number": "+233241234504",
        }
        original_password = account.password
        original_role = account.role
        response = self.client.patch(f"{url}{account.pk}/", payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        account.refresh_from_db()
        for field, value in payload.items():
            self.assertEqual(getattr(account, field), value)
        self.assertEqual(account.password, original_password)
        self.assertEqual(account.role, original_role)
        self.assert_account_response(response.data, account)

    def assert_rejected_update(self, url, account, payload, expected_status):
        """Patch invalid or conflicting data and require the specified HTTP status.

        Include a valid name change in the same request to detect partial writes on rejection.
        """
        original = {field: getattr(account, field) for field in self.contact_fields}
        response = self.client.patch(
            f"{url}{account.pk}/", {"first_name": "Should not persist", **payload},
            format="json",
        )
        self.assertEqual(response.status_code, expected_status)
        account.refresh_from_db()
        self.assertEqual(
            {field: getattr(account, field) for field in self.contact_fields},
            original,
        )

    def assert_deactivation(self, url, account, active_access_status):
        """Deactivate the target account through its role-specific route and verify it remains stored.

        Check its existing access and refresh cookies, then attempt a fresh login with its password.
        """
        target_client = APIClient()
        self.login(target_client, account)
        protected_url = self.admin_url
        # A 403 here shows a valid customer session was recognized before deactivation.
        self.assertEqual(target_client.get(protected_url).status_code, active_access_status)

        response = self.client.patch(
            f"{url}{account.pk}/", {"is_active": False}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        account.refresh_from_db()
        self.assertFalse(account.is_active)

        self.assertEqual(
            target_client.get(protected_url).status_code, status.HTTP_401_UNAUTHORIZED
        )
        self.assertEqual(
            target_client.post("/token/refresh/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        login = APIClient().post(
            "/login/",
            {"email": account.email, "password": self.password},
            format="json",
        )
        self.assertEqual(login.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn("access_token", login.cookies)
        self.assertNotIn("refresh_token", login.cookies)

    def test_W1_02_list_contains_only_administrators(self):
        """W1-02. List administrator accounts and require the customer fixture to be absent."""
        self.assert_account_list(self.admin_url, [self.actor, self.administrator])

    def test_W1_02_retrieve_administrator(self):
        """W1-02. Retrieve a known administrator by ID and verify their returned details."""
        self.assert_account_detail(self.admin_url, self.administrator)

    def test_W1_02_administrator_detail_rejects_unknown_and_customer_ids(self):
        """W1-02. Require HTTP 404 for missing IDs and IDs belonging to customers."""
        for account_id in (0, self.customer.pk):
            with self.subTest(account_id=account_id):
                response = self.client.get(f"{self.admin_url}{account_id}/")
                self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_W1_03_update_administrator_contact_details(self):
        """W1-03. Persist valid administrator contact changes without altering credentials or role."""
        self.assert_contact_update(self.admin_url, self.administrator)

    def test_W1_03_reject_invalid_or_duplicate_administrator_contact_details(self):
        """W1-03. Reject invalid contact fields with 400 and cross-account duplicates with 409.

        Verify that the rejected request leaves the administrator's contact details unchanged.
        """
        cases = (
            ({"email": "invalid"}, status.HTTP_400_BAD_REQUEST),
            ({"phone_number": "invalid"}, status.HTTP_400_BAD_REQUEST),
            ({"email": self.customer.email}, status.HTTP_409_CONFLICT),
            ({"phone_number": self.customer.phone_number}, status.HTTP_409_CONFLICT),
        )
        for payload, expected_status in cases:
            with self.subTest(payload=payload):
                self.assert_rejected_update(
                    self.admin_url, self.administrator, payload, expected_status
                )

    def test_W1_04_deactivate_administrator_and_reject_existing_session(self):
        """W1-04. Deactivate an administrator who can initially reach the protected route.

        Require HTTP 401 for existing access, refresh, and fresh login after deactivation.
        """
        self.assert_deactivation(self.admin_url, self.administrator, status.HTTP_200_OK)

    def customer_creation_payload(self):
        """Return a fresh valid customer payload for each request and validation variant."""
        return {
            "email": "newcustomer@example.com",
            "first_name": "New",
            "last_name": "Customer",
            "phone_number": "+233241234505",
            "password": self.password,
        }

    def test_W1_05_create_customer_with_hashed_password(self):
        """W1-05. Create a customer with HTTP 201 and verify the persisted contact details and role.

        Check that the stored password authenticates correctly and the account has no staff privileges.
        """
        payload = self.customer_creation_payload()
        response = self.client.post(self.customer_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        customer = User.objects.get(email=payload["email"])
        self.assertEqual(customer.role, User.Role.CUSTOMER)
        for field in self.contact_fields:
            self.assertEqual(getattr(customer, field), payload[field])
        self.assertTrue(customer.check_password(payload["password"]))
        self.assertNotEqual(customer.password, payload["password"])
        self.assertFalse(customer.is_staff)
        self.assertFalse(customer.is_superuser)
        self.assert_account_response(response.data, customer)

    def test_W1_05_reject_invalid_or_duplicate_customer_creation(self):
        """W1-05. Reject duplicate email with 409 and invalid input with 400.

        Check that each rejected request leaves the set of stored account IDs unchanged.
        """
        cases = (
            ({"email": self.administrator.email}, status.HTTP_409_CONFLICT),
            ({"email": "invalid"}, status.HTTP_400_BAD_REQUEST),
            ({"first_name": ""}, status.HTTP_400_BAD_REQUEST),
            ({"phone_number": "invalid"}, status.HTTP_400_BAD_REQUEST),
            ({"password": "123"}, status.HTTP_400_BAD_REQUEST),
        )
        original_ids = set(User.objects.values_list("pk", flat=True))
        for changes, expected_status in cases:
            with self.subTest(changes=changes):
                payload = {**self.customer_creation_payload(), **changes}
                response = self.client.post(self.customer_url, payload, format="json")
                self.assertEqual(response.status_code, expected_status)
                self.assertEqual(set(User.objects.values_list("pk", flat=True)), original_ids)

    def test_W1_06_list_contains_only_customers_without_credentials(self):
        """W1-06. List only customers and validate their response fields without exposing credentials."""
        self.assert_account_list(self.customer_url, [self.customer])

    def test_W1_06_retrieve_customer_without_credentials(self):
        """W1-06. Retrieve a known customer by ID and verify that the detail response omits credentials."""
        self.assert_account_detail(self.customer_url, self.customer)

    def test_W1_06_customer_detail_rejects_unknown_and_administrator_ids(self):
        """W1-06. Require HTTP 404 for missing IDs and IDs belonging to administrators.

        First verify that a known customer resolves so an unregistered route cannot satisfy the test.
        """
        self.assert_account_detail(self.customer_url, self.customer)
        for account_id in (0, self.administrator.pk):
            with self.subTest(account_id=account_id):
                response = self.client.get(f"{self.customer_url}{account_id}/")
                self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_W1_07_update_customer_contact_details(self):
        """W1-07. Persist valid customer contact changes without altering credentials or role."""
        self.assert_contact_update(self.customer_url, self.customer)

    def test_W1_07_reject_invalid_or_duplicate_customer_contact_details(self):
        """W1-07. Reject invalid contact fields with 400 and cross-account duplicates with 409.

        Verify that the rejected request leaves the customer's contact details unchanged.
        """
        cases = (
            ({"email": "invalid"}, status.HTTP_400_BAD_REQUEST),
            ({"phone_number": "invalid"}, status.HTTP_400_BAD_REQUEST),
            ({"email": self.administrator.email}, status.HTTP_409_CONFLICT),
            ({"phone_number": self.administrator.phone_number}, status.HTTP_409_CONFLICT),
        )
        for payload, expected_status in cases:
            with self.subTest(payload=payload):
                self.assert_rejected_update(
                    self.customer_url, self.customer, payload, expected_status
                )

    def test_W1_07_deactivate_customer_and_reject_existing_session(self):
        """W1-07. Deactivate a customer and verify that access, refresh, and fresh login return 401.

        Before deactivation, the administrator route returns 403 because it recognizes the customer role.
        """
        self.assert_deactivation(self.customer_url, self.customer, status.HTTP_403_FORBIDDEN)

class AccountPermissionTests(APITestCase):
    """Exercise account permissions through the router with real login cookies."""

    password = "Permission-login-79!April"
    profile_url = "/api/users/me/"
    collections = ("/api/users/admin/", "/api/users/customer/")

    @classmethod
    def setUpTestData(cls):
        """Create an administrator and two distinct customers for role and ownership checks."""
        cls.administrator = cls.create_account("admin", "+233241234511", User.Role.ADMINISTRATOR)
        cls.customer = cls.create_account("customer", "+233241234512", User.Role.CUSTOMER)
        cls.peer = cls.create_account("peer", "+233241234513", User.Role.CUSTOMER)

    @classmethod
    def create_account(cls, name, phone, role):
        """Return an active, verified account with a password usable at the login endpoint."""
        return User.objects.create_user(
            email=f"{name}@example.test", phone_number=phone, first_name=name,
            last_name="Permission", role=role, password=cls.password, email_is_verified=True,
        )

    def signed_in_client(self, account):
        """Use a separate cookie jar for the supplied administrator or customer."""
        client = APIClient()
        response = client.post(
            "/login/", {"email": account.email, "password": self.password}, format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", client.cookies)
        return client

    def management_requests(self):
        """Yield each collection read and write using valid targets and payloads."""
        creation = {
            "email": "new@example.test", "phone_number": "+233241234514",
            "first_name": "New", "last_name": "Account", "password": self.password,
        }
        for collection, account in zip(self.collections, (self.administrator, self.peer)):
            detail = f"{collection}{account.pk}/"
            yield "get", collection, {}
            yield "get", detail, {}
            yield "post", collection, creation
            yield "patch", detail, {"first_name": "Changed", "is_active": False}

    def assert_denied_without_account_changes(self, client, action, url, payload, expected):
        """Check the denial and compare persisted rows to detect side effects."""
        before = list(User.objects.order_by("pk").values())
        response = getattr(client, action)(url, payload, format="json")
        self.assertEqual(list(User.objects.order_by("pk").values()), before)
        self.assertEqual(response.status_code, expected)

    def test_W3_01_guest_cannot_write_to_account_collections(self):
        """W3-01. Anonymous create and PATCH requests return 401 without changing accounts."""
        for action, url, payload in self.management_requests():
            if action in ("post", "patch"):
                with self.subTest(action=action, url=url):
                    self.assert_denied_without_account_changes(
                        self.client, action, url, payload, status.HTTP_401_UNAUTHORIZED
                    )

    def test_W3_01_guest_cannot_view_own_profile(self):
        """W3-01. Own-profile access requires a valid access cookie."""
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn("email", response.data)

    def test_W3_02_customer_cannot_manage_accounts_in_either_collection(self):
        """W3-02. Authenticated customers get 403 for every mounted management action."""
        client = self.signed_in_client(self.customer)
        for action, url, payload in self.management_requests():
            with self.subTest(action=action, url=url):
                self.assert_denied_without_account_changes(
                    client, action, url, payload, status.HTTP_403_FORBIDDEN
                )

    def test_W3_03_profile_cannot_be_selected_by_customer_supplied_identifier(self):
        """W3-03. A peer identifier cannot replace the account bound to the access cookie."""
        client = self.signed_in_client(self.customer)
        response = client.get(self.profile_url, {"id": self.peer.pk, "email": self.peer.email})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], self.customer.pk)
        self.assertNotContains(response, self.peer.email)
        self.assertNotContains(response, self.peer.phone_number)

        detail = client.get(f"{self.profile_url}{self.peer.pk}/")
        self.assertEqual(detail.status_code, status.HTTP_404_NOT_FOUND)
        self.assertNotContains(detail, self.peer.email, status_code=status.HTTP_404_NOT_FOUND)

        admin = self.signed_in_client(self.administrator)
        managed = admin.get(f"{self.collections[1]}{self.peer.pk}/")
        self.assertEqual(managed.status_code, status.HTTP_200_OK)
        self.assertEqual(managed.data["id"], self.peer.pk)
        self.assertEqual(managed.data["email"], self.peer.email)

    def test_W3_05_customer_profile_rejects_privilege_changes(self):
        """W3-05. The profile is read-only even when submitted fields request elevated privileges."""
        client = self.signed_in_client(self.customer)
        payload = {
            "role": User.Role.ADMINISTRATOR, "is_staff": True,
            "is_superuser": True, "is_active": False,
        }
        for action in ("post", "put", "patch", "delete"):
            with self.subTest(action=action):
                self.assert_denied_without_account_changes(
                    client, action, self.profile_url, payload,
                    status.HTTP_405_METHOD_NOT_ALLOWED,
                )

class EmailVerificationTests(APITestCase):
    """Verify that account confirmation uses the configured Django mail backend."""

    def test_verify_email_from_delivered_link_and_enable_login(self):
        """Send one message, confirm its token, and enable login for the intended account."""
        password = "Email-verification-92!April"
        account = User.objects.create_user(
            email="verify@example.test", phone_number="+233241234570", password=password,
        )
        credentials = {"email": account.email, "password": password}
        self.assertEqual(
            self.client.post("/login/", credentials, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        initial_mail_count = len(mail.outbox)
        request_url = reverse("users:email-verification-request")
        response = self.client.post(request_url, {"email": account.email}, format="json")
        unknown = self.client.post(request_url, {"email": "unknown@example.test"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual((unknown.status_code, unknown.data), (response.status_code, response.data))
        self.assertEqual(len(mail.outbox), initial_mail_count + 1)
        message = mail.outbox[-1]
        self.assertEqual(message.to, [account.email])

        # Read the credentials from the delivered message rather than generating them in the test.
        link = next(line for line in message.body.splitlines() if line.startswith("http"))
        parsed = urlsplit(link)
        confirm_url = reverse("users:email-verification-confirm")
        self.assertEqual(parsed.path, confirm_url)
        query = parse_qs(parsed.query)
        payload = {"uid": query["uid"][0], "token": query["token"][0]}
        invalid = self.client.post(confirm_url, {**payload, "token": "invalid"}, format="json")
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)
        account.refresh_from_db()
        self.assertFalse(account.email_is_verified)

        confirmed = self.client.post(confirm_url, payload, format="json")
        self.assertEqual(confirmed.status_code, status.HTTP_200_OK)
        account.refresh_from_db()
        self.assertTrue(account.email_is_verified)
        self.assertEqual(
            self.client.post(confirm_url, payload, format="json").status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.post("/login/", credentials, format="json").status_code,
            status.HTTP_200_OK,
        )

class SeedSuperuserTests(APITestCase):
    """Exercise safe initial account creation through the management command."""

    identity = {
        "email": "bootstrap@example.test",
        "first_name": "Store",
        "last_name": "Operator",
        "phone_number": "+233241239998",
    }
    password = "Operator-seed-82!Choice"
    prompt_path = "apps.users.management.commands.seed_superuser.getpass"

    def test_seed_superuser_can_sign_in_to_django_admin(self):
        """Create an active staff superuser with a hashed password and admin access."""
        with patch(self.prompt_path, side_effect=[self.password, self.password]):
            call_command("seed_superuser", stdout=StringIO(), **self.identity)

        account = User.objects.get(email=self.identity["email"])
        self.assertTrue(account.is_active)
        self.assertTrue(account.is_staff)
        self.assertTrue(account.is_superuser)
        self.assertEqual(account.role, User.Role.ADMINISTRATOR)
        self.assertTrue(account.check_password(self.password))
        self.assertNotEqual(account.password, self.password)
        self.assertTrue(self.client.login(username=account.email, password=self.password))
        self.assertEqual(self.client.get("/admin/").status_code, status.HTTP_200_OK)

        # A second invocation must neither prompt again nor reset the password.
        with patch(self.prompt_path) as prompt:
            call_command("seed_superuser", stdout=StringIO(), **self.identity)
        prompt.assert_not_called()
        self.assertEqual(User.objects.filter(email=self.identity["email"]).count(), 1)
        account.refresh_from_db()
        self.assertTrue(account.check_password(self.password))

    def test_seed_superuser_rejects_existing_customer(self):
        """Refuse to grant privileges to an existing account using the requested email."""
        account = User.objects.create_user(**self.identity, password=self.password)
        with patch(self.prompt_path) as prompt:
            with self.assertRaises(CommandError):
                call_command("seed_superuser", stdout=StringIO(), **self.identity)
        prompt.assert_not_called()
        account.refresh_from_db()
        self.assertFalse(account.is_staff)
        self.assertFalse(account.is_superuser)
        self.assertEqual(account.role, User.Role.CUSTOMER)

    def test_seed_superuser_rejects_mismatched_passwords(self):
        """Leave no account behind when the password confirmation differs."""
        with patch(self.prompt_path, side_effect=[self.password, "different"]):
            with self.assertRaises(CommandError):
                call_command("seed_superuser", stdout=StringIO(), **self.identity)
        self.assertFalse(User.objects.filter(email=self.identity["email"]).exists())