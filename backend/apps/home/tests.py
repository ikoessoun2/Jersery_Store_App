"""API tests for cookie authentication, account profiles, and password reset."""

import re
from datetime import timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

User = get_user_model()


class LoginAndCredentialValidationTests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.email = "test@example.com"
        cls.password = "StrongPassword123!"

        cls.user = User.objects.create_user(
            email=cls.email,
            password=cls.password,
            email_is_verified=True,
        )

    def setUp(self):
        self.url = reverse("login")

    # AUTH-001
    def test_login_with_valid_credentials(self):
        """
        Verify that login succeeds with HTTP 200 OK
        when valid email and password credentials are supplied.
        Verify that access and refresh JWT cookies are issued
        with the HttpOnly attribute.
        """
        response = self.client.post(
            self.url,
            {
                "email": self.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertIn("access_token", response.cookies)
        self.assertIn("refresh_token", response.cookies)

        self.assertTrue(response.cookies["access_token"]["httponly"])
        self.assertTrue(response.cookies["refresh_token"]["httponly"])

        self.assertEqual(response.data["detail"], "Login successful.")

    # AUTH-002
    def test_login_with_incorrect_password(self):
        """
        Verify that login fails with HTTP 401 Unauthorized
        when a registered email is supplied with an incorrect password.
        Verify that no JWT cookies are issued.
        """
        response = self.client.post(
            self.url,
            {
                "email": self.email,
                "password": "IncorrectPassword123!",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.assertNotIn("access_token", response.cookies)
        self.assertNotIn("refresh_token", response.cookies)

    # AUTH-003
    def test_login_with_nonexistent_email(self):
        """
        Verify that login fails with HTTP 401 Unauthorized
        when an email address that is not registered is supplied.
        """
        response = self.client.post(
            self.url,
            {
                "email": "nonexistent@example.com",
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.assertNotIn("access_token", response.cookies)
        self.assertNotIn("refresh_token", response.cookies)

    # AUTH-004
    def test_login_without_email(self):
        """
        Verify that login fails with HTTP 400 Bad Request
        when the email field is omitted from the request payload.
        """
        response = self.client.post(
            self.url,
            {
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertNotIn("access_token", response.cookies)
        self.assertNotIn("refresh_token", response.cookies)

    # AUTH-005
    def test_login_without_password(self):
        """
        Verify that login fails with HTTP 400 Bad Request
        when the password field is omitted.
        Verify that no JWT cookies are issued.
        """
        response = self.client.post(
            self.url,
            {
                "email": self.email,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertNotIn("access_token", response.cookies)
        self.assertNotIn("refresh_token", response.cookies)

    # AUTH-006
    def test_login_with_empty_credentials(self):
        """
        Verify that login fails with HTTP 400 Bad Request
        when both email and password are empty.
        Verify that no JWT cookies are issued.
        """
        response = self.client.post(
            self.url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertNotIn("access_token", response.cookies)
        self.assertNotIn("refresh_token", response.cookies)

    # AUTH-007
    def test_login_with_inactive_account(self):
        """
        Verify that login fails with HTTP 401 Unauthorized
        when valid credentials are supplied for an inactive account.
        Verify that no JWT cookies are issued.
        """
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        response = self.client.post(
            self.url,
            {
                "email": self.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.assertNotIn("access_token", response.cookies)
        self.assertNotIn("refresh_token", response.cookies)

    # AUTH-008
    def test_login_with_unverified_account(self):
        """
        Verify that login fails with HTTP 401 Unauthorized
        when valid credentials are supplied for an unverified account.
        Verify that no JWT cookies are issued.
        """
        self.user.email_is_verified = False
        self.user.save(update_fields=["email_is_verified"])

        response = self.client.post(
            self.url,
            {
                "email": self.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.assertNotIn("access_token", response.cookies)
        self.assertNotIn("refresh_token", response.cookies)

    # AUTH-009
    def test_login_with_email_containing_whitespace(self):
        """
        Verify that login succeeds when the email address
        contains leading and trailing whitespace.
        Verify that JWT cookies are issued.
        """
        response = self.client.post(
            self.url,
            {
                "email": f"  {self.email}  ",
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("access_token", response.cookies)
        self.assertIn("refresh_token", response.cookies)





class TestLoginAuthenticationSecurity(APITestCase):

    def setUp(self):
        self.login_url = reverse("login")

        self.password = "TestPassword123!"

        self.user = User.objects.create_user(
            email="test@example.com",
            password=self.password,
            email_is_verified=True,
        )

    def test_successful_login_sets_access_cookie(self):
        """
        AUTH-011: Successful login generates an access token.
        Expected: Access cookie is set.
        """
        response = self.client.post(
            self.login_url,
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # AUTH-011: Access cookie
        self.assertIn("access_token", response.cookies)
        self.assertTrue(response.cookies["access_token"].value)
        self.assertTrue(response.cookies["access_token"]["httponly"])

        # AUTH-012: Refresh cookie
        self.assertIn("refresh_token", response.cookies)
        self.assertTrue(response.cookies["refresh_token"].value)
        self.assertTrue(response.cookies["refresh_token"]["httponly"])


    def test_login_cookies_have_configured_expiration_times(self):
        """
        AUTH-015: Cookies have configured expiration times.
        Expected: Correct Max-Age values are set.
        """
        response = self.client.post(
            self.login_url,
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verify access cookie expiration
        access_cookie = response.cookies["access_token"]
        self.assertEqual(
            int(access_cookie["max-age"]),
            settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds(),
        )

        # Verify refresh cookie expiration
        refresh_cookie = response.cookies["refresh_token"]
        self.assertEqual(
            int(refresh_cookie["max-age"]),
            settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds(),
        )

    def test_login_cookies_use_configured_samesite_policy(self):
        """
        AUTH-016: Cookies use configured SameSite policy.
        Expected: Correct SameSite attribute is set.
        """
        response = self.client.post(
            self.login_url,
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        expected_samesite = settings.AUTH_COOKIE_SAMESITE

        # Access cookie
        access_cookie = response.cookies["access_token"]
        self.assertEqual(
            access_cookie["samesite"],
            expected_samesite,
        )

        # Refresh cookie
        refresh_cookie = response.cookies["refresh_token"]
        self.assertEqual(
            refresh_cookie["samesite"],
            expected_samesite,
        )

    def test_production_login_cookies_are_secure(self):
        """
        AUTH-017: Production cookies use Secure.
        Expected:
        - local.py: Secure is False.
        - prod.py: Secure is True.
        """
        response = self.client.post(
            self.login_url,
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        settings_module = settings.SETTINGS_MODULE

        if settings_module.endswith(".local"):
            self.assertFalse(settings.AUTH_COOKIE_SECURE)

        elif settings_module.endswith(".prod"):
            self.assertTrue(settings.AUTH_COOKIE_SECURE)

        else:
            self.fail(f"Unexpected settings module: {settings_module}")

        self.assertEqual(
            bool(response.cookies["access_token"]["secure"]),
            settings.AUTH_COOKIE_SECURE,
        )

        self.assertEqual(
            bool(response.cookies["refresh_token"]["secure"]),
            settings.AUTH_COOKIE_SECURE,
        )

    def test_refresh_cookie_has_restricted_path(self):
        """
        AUTH-018: Refresh cookie has restricted path.
        Expected: Refresh cookie is restricted to authentication endpoints.
        """
        response = self.client.post(
            self.login_url,
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        refresh_cookie = response.cookies["refresh_token"]

        self.assertEqual(
            refresh_cookie["path"],
            settings.AUTH_COOKIE_REFRESH_PATH,
        )

    def test_successful_login_does_not_expose_tokens_in_response_body(self):
        """
        AUTH-019: Successful login does not expose JWTs in JSON response.
        Expected: Access and refresh tokens are absent from response body.
        """
        response = self.client.post(
            self.login_url,
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)
        self.assertNotIn("access_token", response.data)
        self.assertNotIn("refresh_token", response.data)
        def contains_token(data):
            if isinstance(data, dict):
                for key, value in data.items():
                    if key.lower() in {
                        "access",
                        "refresh",
                        "access_token",
                        "refresh_token",
                    }:
                        return True

                    if contains_token(value):
                        return True

            elif isinstance(data, list):
                return any(contains_token(item) for item in data)

            return False
        self.assertFalse(contains_token(response.data))



class TestAccessTokenAuthentication(APITestCase):
    """
    Tests authentication of requests to protected endpoints
    using JWT access tokens stored in HTTP cookies.
    """

    def setUp(self):
        """
        Prepare an active, verified user and obtain a valid
        access token through the actual login endpoint.
        """
        self.login_url = reverse("login")
        self.protected_url = reverse("users:admin-list")  # Replace with your protected endpoint.

        self.password = "TestPassword123!"

        self.user = User.objects.create_user(
            email="test@example.com",
            password=self.password,
            role=User.Role.ADMINISTRATOR,
            email_is_verified=True,
            is_active=True,
            is_superuser = True,
        )

        # Authenticate the test user to obtain a valid access cookie.
        login_response = self.client.post(
            self.login_url,
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        # Ensure the authentication setup succeeds before testing authorization.
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)

        # Extract the access token issued by the login endpoint.
        self.access_token = login_response.cookies["access_token"].value

    def test_protected_endpoint_accepts_valid_access_cookie(self):
        """
        AUTH-020: Access protected endpoint with valid access cookie.

        Expected result:
        - The request is authenticated successfully.
        - The protected endpoint returns HTTP 200 OK.
        """

        # Attach the valid access token to the request as a cookie.
        self.client.cookies["access_token"] = self.access_token

        # Attempt to access the protected endpoint.
        response = self.client.get(self.protected_url)

        # Verify that the authenticated request is permitted.
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_AUTH_021_access_protected_endpoint_without_access_cookie(self):
        """
        AUTH-021:
        Attempt to access a protected endpoint without an access cookie.

        Expected result:
        - The request is unauthenticated.
        - The protected endpoint returns HTTP 401 Unauthorized.
        """

        # Remove the access cookie obtained during test setup.
        self.client.cookies.pop("access_token", None)

        # Attempt to access the protected endpoint without authentication.
        response = self.client.get(self.protected_url)

        # Verify that access is denied due to missing authentication.
        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_AUTH_022_access_protected_endpoint_with_invalid_token(self):
        """
        AUTH-022:
        Attempt to access a protected endpoint using an invalid access token.

        Expected result:
        - The request is rejected during authentication.
        - The protected endpoint returns HTTP 401 Unauthorized.
        """

        # Replace the valid access token with an invalid token.
        self.client.cookies["access_token"] = "invalid.access.token"

        # Attempt to access the protected endpoint.
        response = self.client.get(self.protected_url)

        # Verify that authentication fails.
        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_AUTH_023_access_protected_endpoint_with_expired_access_token(self):
        """
        AUTH-023:
        Attempt to access a protected endpoint using an expired access token.

        Expected result:
        - The token is recognized as expired.
        - The request returns HTTP 401 Unauthorized.
        """

        # Generate a valid access token for the test user.
        expired_token = AccessToken.for_user(self.user)

        # Set the token expiration time to the past.
        expired_token.set_exp(
            from_time=timezone.now() - timedelta(minutes=10),
            lifetime=timedelta(minutes=5),
        )

        # Attach the expired token to the access cookie.
        self.client.cookies["access_token"] = str(expired_token)

        # Attempt to access the protected endpoint.
        response = self.client.get(self.protected_url)

        # Verify that authentication rejects the expired token.
        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_AUTH_024_access_protected_endpoint_with_malformed_token(self):
        """
        AUTH-024:
        Attempt to access a protected endpoint using a malformed access token.

        Expected result:
        - The authentication class rejects the malformed token.
        - The protected endpoint returns HTTP 401 Unauthorized.
        """

        # Provide a token that does not follow the JWT structure.
        malformed_token = "this-is-not-a-valid-jwt"

        # Attach the malformed token to the access cookie.
        self.client.cookies["access_token"] = malformed_token

        # Attempt to access the protected endpoint.
        response = self.client.get(self.protected_url)

        # Verify that authentication rejects the malformed token.
        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_AUTH_025_access_protected_endpoint_with_refresh_token_in_access_cookie(self):
        """
        AUTH-025:
        Attempt to access a protected endpoint using a refresh token
        stored in the access cookie.

        Expected: 401 Unauthorized.
        """

        # Generate a refresh token for the test user.
        refresh_token = RefreshToken.for_user(self.user)

        # Extract the refresh token string.
        refresh_token_string = str(refresh_token)

        # Place the refresh token in the access cookie.
        self.client.cookies["access_token"] = refresh_token_string

        # Attempt to access the protected endpoint.
        response = self.client.get(self.protected_url)

        # Verify that the refresh token is rejected.
        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

    def test_AUTH_026_access_protected_endpoint_with_tampered_token(self):
        """
        AUTH-026:
        Attempt to access a protected endpoint using a tampered access token.

        Expected: 401 Unauthorized.
        """

        # Generate a valid access token.
        valid_token = AccessToken.for_user(self.user)

        # Modify the token to invalidate its signature.
        tampered_token = f"{str(valid_token)}tampered"

        # Attach the tampered token to the access cookie.
        self.client.cookies["access_token"] = tampered_token

        # Attempt to access the protected endpoint.
        response = self.client.get(self.protected_url)

        # Verify that the tampered token is rejected.
        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )


    def test_AUTH_027_access_protected_endpoint_after_account_deactivation(self):
        """
        AUTH-027:
        Attempt to access a protected endpoint after account deactivation.

        Expected result:
        - The previously issued access token is rejected.
        - Access to the protected endpoint is denied.
        """

        # Deactivate the user after obtaining a valid access token.
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        # Attach the previously issued valid access token.
        self.client.cookies["access_token"] = self.access_token

        # Attempt to access the protected endpoint.
        response = self.client.get(self.protected_url)

        # Verify that the inactive account cannot access the endpoint.
        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )




class TestRefreshTokenAuthentication(APITestCase):
    """
    Tests refresh-token authentication using JWT tokens
    stored in HTTP cookies.
    """

    def setUp(self):
        """
        Create an active user and obtain valid access and refresh
        tokens through the actual login endpoint.
        """

        self.login_url = reverse("login")
        self.refresh_url = reverse("token_refresh")

        self.password = "TestPassword123!"

        self.user = User.objects.create_user(
            email="refresh_test@example.com",
            password=self.password,
            role=User.Role.ADMINISTRATOR,
            email_is_verified=True,
            is_active=True,
            is_superuser=False,
            is_staff=False,
        )

        # Authenticate through the actual login endpoint.
        login_response = self.client.post(
            self.login_url,
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            login_response.status_code,
            status.HTTP_200_OK,
        )

        # Extract tokens issued during login.
        self.access_token = login_response.cookies["access_token"].value
        self.refresh_token = login_response.cookies["refresh_token"].value

    def test_AUTH_028_refresh_using_valid_refresh_cookie(self):
        """
        AUTH-028:
        Refresh using a valid refresh cookie.

        Expected: A new access token is issued.
        """

        self.client.cookies["refresh_token"] = self.refresh_token

        response = self.client.post(self.refresh_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", response.cookies)

    def test_AUTH_029_refresh_without_refresh_cookie(self):
        """
        AUTH-029:
        Attempt to refresh without providing a refresh cookie.

        Expected: 401 Unauthorized.
        """

        self.client.cookies.pop("refresh_token", None)

        response = self.client.post(self.refresh_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_AUTH_030_refresh_using_invalid_refresh_token(self):
        """
        AUTH-030:
        Attempt to refresh using an invalid refresh token.

        Expected: 401 Unauthorized.
        """

        self.client.cookies["refresh_token"] = "invalid.refresh.token"

        response = self.client.post(self.refresh_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_AUTH_031_refresh_using_expired_refresh_token(self):
        """
        AUTH-031:
        Attempt to refresh using an expired refresh token.

        Expected: 401 Unauthorized.
        """

        # Generate a valid refresh token.
        expired_token = RefreshToken.for_user(self.user)

        # Set its expiration time in the past.
        expired_token.set_exp(
            from_time=timezone.now() - timedelta(minutes=10),
            lifetime=timedelta(minutes=5),
        )

        self.client.cookies["refresh_token"] = str(expired_token)

        response = self.client.post(self.refresh_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_AUTH_032_refresh_using_access_token_instead_of_refresh_token(self):
        """
        AUTH-032:
        Attempt to refresh using an access token instead of a refresh token.

        Expected: 401 Unauthorized.
        """

        self.client.cookies["refresh_token"] = self.access_token

        response = self.client.post(self.refresh_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_AUTH_033_refresh_token_rotation(self):
        """
        AUTH-033:
        Refresh using a valid refresh token and verify token rotation.

        Expected: A new refresh token is issued.
        """

        old_refresh_token = self.refresh_token

        self.client.cookies["refresh_token"] = old_refresh_token

        response = self.client.post(self.refresh_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("refresh_token", response.cookies)

        new_refresh_token = response.cookies["refresh_token"].value

        # Verify that rotation produced a different refresh token.
        self.assertNotEqual(
            old_refresh_token,
            new_refresh_token,
        )

    def test_AUTH_034_reuse_previously_rotated_refresh_token(self):
        """
        AUTH-034:
        Attempt to reuse a refresh token after it has been rotated.

        Expected: The previously rotated token is rejected.
        """

        old_refresh_token = self.refresh_token

        # First refresh: rotate the original refresh token.
        self.client.cookies["refresh_token"] = old_refresh_token

        first_response = self.client.post(self.refresh_url)

        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIn("refresh_token", first_response.cookies)

        new_refresh_token = first_response.cookies["refresh_token"].value

        self.assertNotEqual(
            old_refresh_token,
            new_refresh_token,
        )

        # Second refresh: attempt to reuse the original token.
        self.client.cookies["refresh_token"] = old_refresh_token

        second_response = self.client.post(self.refresh_url)

        self.assertEqual(
            second_response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_AUTH_035_refresh_token_after_account_deactivation(self):
        """
        AUTH-035:
        Attempt to refresh after the associated account has been deactivated.

        Expected: The refresh request is rejected.
        """

        # Deactivate the account after obtaining the refresh token.
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        self.client.cookies["refresh_token"] = self.refresh_token

        response = self.client.post(self.refresh_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )


from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from apps.users.models import User


class TestLogoutAuthentication(APITestCase):
    """
    Tests logout functionality using refresh tokens stored in HTTP-only cookies.
    """

    def setUp(self):
        """
        Create an authenticated user and obtain valid authentication cookies.
        """

        self.login_url = reverse("login")
        self.logout_url = reverse("token_logout")
        self.refresh_url = reverse("token_refresh")

        self.password = "TestPassword123!"

        self.user = User.objects.create_user(
            email="logouttest@example.com",
            phone_number="+233241234567",
            first_name="Logout",
            last_name="Tester",
            password=self.password,
            role=User.Role.ADMINISTRATOR,
            email_is_verified=True,
            is_active=True,
        )

        # Authenticate the user through the actual login endpoint.
        login_response = self.client.post(
            self.login_url,
            {
                "email": self.user.email,
                "password": self.password,
            },
            format="json",
        )

        self.assertEqual(
            login_response.status_code,
            status.HTTP_200_OK,
        )

        # Store the issued tokens for subsequent logout tests.
        self.access_token = login_response.cookies["access_token"].value
        self.refresh_token = login_response.cookies["refresh_token"].value

    def test_AUTH_036_logout_with_valid_refresh_cookie(self):
        """
        AUTH-036:
        Logout using a valid refresh token stored in a cookie.

        Expected: 200 OK.
        """

        response = self.client.post(self.logout_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_AUTH_037_logout_clears_access_cookie(self):
        """
        AUTH-037:
        Verify that logout instructs the browser to delete the access cookie.

        Expected: Access cookie deletion instruction is returned.
        """

        response = self.client.post(self.logout_url)

        self.assertIn("access_token", response.cookies)

        self.assertEqual(
            response.cookies["access_token"]["max-age"],
            0,
        )

    def test_AUTH_038_logout_clears_refresh_cookie(self):
        """
        AUTH-038:
        Verify that logout instructs the browser to delete the refresh cookie.

        Expected: Refresh cookie deletion instruction is returned.
        """

        response = self.client.post(self.logout_url)

        self.assertIn("refresh_token", response.cookies)

        self.assertEqual(
            response.cookies["refresh_token"]["max-age"],
            0,
        )

    def test_AUTH_039_logout_blacklists_refresh_token(self):
        """
        AUTH-039:
        Verify that logout blacklists the refresh token.

        Expected: The previously issued refresh token can no longer be validated.
        """

        response = self.client.post(self.logout_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        # Attempting to construct the previously issued refresh token
        # should fail because it has been blacklisted.
        with self.assertRaises(TokenError):
            RefreshToken(self.refresh_token)

    def test_AUTH_040_reuse_refresh_token_after_logout(self):
        """
        AUTH-040:
        Attempt to refresh tokens using a refresh token after logout.

        Expected: 401 Unauthorized.
        """

        # Log out and invalidate the original refresh token.
        logout_response = self.client.post(self.logout_url)

        self.assertEqual(
            logout_response.status_code,
            status.HTTP_200_OK,
        )

        # Restore the old refresh token to simulate someone reusing it.
        self.client.cookies["refresh_token"] = self.refresh_token

        response = self.client.post(self.refresh_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_AUTH_041_logout_without_authentication(self):
        """
        AUTH-041:
        Attempt to log out without providing a refresh token.

        Expected: 401 Unauthorized.
        """

        # Remove both authentication cookies.
        self.client.cookies.pop("access_token", None)
        self.client.cookies.pop("refresh_token", None)

        response = self.client.post(self.logout_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

class AccountSessionAcceptanceTests(APITestCase):
    """Cover developer-plan cases W2-01 and W2-03 through W2-06.

    Use HTTP requests with the normal cookie flow. The reset tests only read
    links delivered to the Django test outbox, as a user would from their inbox.
    """

    password = "Original-login-47!March"
    replacement = "Replacement-login-95!August"
    profile_url = "/api/users/me/"
    reset_url = "/password-reset/"
    confirm_url = "/password-reset/confirm/"

    @classmethod
    def setUpTestData(cls):
        """Create active, verified accounts with distinct identities for each role."""
        cls.accounts = [
            User.objects.create_user(
                email=email,
                password=cls.password,
                phone_number=phone,
                first_name=name,
                last_name="Session",
                role=role,
                email_is_verified=True,
            )
            for email, phone, name, role in (
                ("admin@example.com", "+233241234501", "Admin", User.Role.ADMINISTRATOR),
                ("customer@example.com", "+233241234502", "Customer", User.Role.CUSTOMER),
            )
        ]

    def login(self, client, account, password):
        """Submit credentials on the given client and return the HTTP response."""
        return client.post(
            reverse("login"), {"email": account.email, "password": password}, format="json"
        )

    def request_reset(self, email):
        """Request a reset without an authenticated session."""
        return APIClient().post(self.reset_url, {"email": email}, format="json")

    def reset_credentials(self, account):
        """Read the account ID and token from the newly delivered reset link."""
        previous_count = len(mail.outbox)
        response = self.request_reset(account.email)
        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(len(mail.outbox), previous_count + 1)
        message = mail.outbox[-1]
        self.assertEqual(message.to, [account.email])
        for link in re.findall(r"https?://[^\s<>]+", message.body):
            query = parse_qs(urlsplit(link).query)
            if "uid" in query and "token" in query:
                return {"uid": query["uid"][0], "token": query["token"][0]}
        self.fail("Reset email did not include a link with uid and token query parameters.")

    def confirm_reset(self, credentials, password):
        """Submit the delivered credentials and replacement password as an anonymous user."""
        return APIClient().post(
            self.confirm_url, {**credentials, "new_password": password}, format="json"
        )

    def test_W2_01_login_issues_cookies_for_both_roles(self):
        """W2-01. Verified administrators and customers both receive session cookies."""
        for account in self.accounts:
            with self.subTest(role=account.role):
                response = self.login(APIClient(), account, self.password)
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                for name in ("access_token", "refresh_token"):
                    self.assertTrue(response.cookies[name].value)
                    self.assertTrue(response.cookies[name]["httponly"])

    def test_W2_03_reset_request_does_not_disclose_account_existence(self):
        """W2-03. Return the same response for known and unknown addresses.

        The outbox should contain exactly one message addressed to the known
        account after both requests.
        """
        account = self.accounts[1]
        previous_count = len(mail.outbox)
        known = self.request_reset(account.email)
        unknown = self.request_reset("unregistered@example.com")

        self.assertEqual(known.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(unknown.status_code, known.status_code)
        self.assertEqual(unknown.json(), known.json())
        self.assertEqual(len(mail.outbox), previous_count + 1)
        self.assertEqual(mail.outbox[-1].to, [account.email])

    def test_W2_04_valid_reset_changes_password_for_both_roles(self):
        """W2-04. A delivered token replaces the password and rejects the old login."""
        for account in self.accounts:
            with self.subTest(role=account.role):
                credentials = self.reset_credentials(account)
                response = self.confirm_reset(credentials, self.replacement)

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                account.refresh_from_db()
                self.assertTrue(account.check_password(self.replacement))
                self.assertNotEqual(account.password, self.replacement)
                self.assertEqual(
                    self.login(APIClient(), account, self.password).status_code,
                    status.HTTP_401_UNAUTHORIZED,
                )
                self.assertEqual(
                    self.login(APIClient(), account, self.replacement).status_code,
                    status.HTTP_200_OK,
                )

    def test_W2_05_invalid_token_preserves_password(self):
        """W2-05. An invalid token returns 400 and leaves the original hash intact."""
        account = self.accounts[1]
        credentials = self.reset_credentials(account)
        original_hash = account.password
        response = self.confirm_reset({**credentials, "token": "invalid"}, self.replacement)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        account.refresh_from_db()
        self.assertEqual(account.password, original_hash)

    @override_settings(PASSWORD_RESET_TIMEOUT=0)
    def test_W2_05_expired_token_preserves_password(self):
        """W2-05. Simulate time passing after email delivery and reject the expired token."""
        account = self.accounts[1]
        credentials = self.reset_credentials(account)
        original_hash = account.password
        # Advance the Django reset-token clock without sleeping during the suite.
        with patch.object(
            default_token_generator, "_now",
            return_value=default_token_generator._now() + timedelta(seconds=5),
        ):
            response = self.confirm_reset(credentials, self.replacement)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        account.refresh_from_db()
        self.assertEqual(account.password, original_hash)

    def test_W2_05_consumed_token_cannot_replace_password_again(self):
        """W2-05. Reuse of a successfully redeemed token returns 400."""
        account = self.accounts[1]
        credentials = self.reset_credentials(account)
        first = self.confirm_reset(credentials, self.replacement)
        self.assertEqual(first.status_code, status.HTTP_200_OK)

        account.refresh_from_db()
        updated_hash = account.password
        replay = self.confirm_reset(credentials, self.password)
        self.assertEqual(replay.status_code, status.HTTP_400_BAD_REQUEST)
        account.refresh_from_db()
        self.assertEqual(account.password, updated_hash)

    def test_W2_05_invalid_replacement_preserves_password(self):
        """W2-05. A weak replacement returns 400 and leaves the original hash intact."""
        account = self.accounts[1]
        credentials = self.reset_credentials(account)
        original_hash = account.password
        response = self.confirm_reset(credentials, "123")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        account.refresh_from_db()
        self.assertEqual(account.password, original_hash)

    def test_W2_06_profile_returns_only_the_signed_in_account(self):
        """W2-06. Each role can read its own identity without credentials or peer data."""
        for account, other in (self.accounts, reversed(self.accounts)):
            with self.subTest(role=account.role):
                client = APIClient()
                self.assertEqual(self.login(client, account, self.password).status_code, 200)
                response = client.get(self.profile_url)

                self.assertEqual(response.status_code, status.HTTP_200_OK)
                data = response.json()
                self.assertEqual(data["id"], account.pk)
                self.assertEqual(data["email"], account.email)
                self.assertEqual(data["role"], account.role)
                for field in ("password", "access_token", "refresh_token"):
                    self.assertNotIn(field, data)
                self.assertNotContains(response, other.email)
                self.assertNotContains(response, other.phone_number)
