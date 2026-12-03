"""Exercise the actual browser CSRF and CORS boundary with Django enforcement enabled."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase

from apps.catalog.models import Category


User = get_user_model()
TRUSTED_ORIGIN = "http://localhost:5173"


@override_settings(
    CORS_ALLOWED_ORIGINS=[TRUSTED_ORIGIN],
    CSRF_TRUSTED_ORIGINS=[TRUSTED_ORIGIN],
    CORS_ALLOW_CREDENTIALS=True,
)
class BrowserSecurityTests(APITestCase):
    """Verify preflight and authenticated writes with real cookie and token checks."""

    @classmethod
    def setUpTestData(cls):
        """Create a verified administrator with access to catalog mutations."""
        cls.password = "Cookie-CSRF-8063!Admin"
        cls.admin = User.objects.create_user(
            email="browser-security@example.test", password=cls.password,
            phone_number="+233241234596", role=User.Role.ADMINISTRATOR,
            email_is_verified=True,
        )

    def setUp(self):
        """Enable the checks the ordinary DRF test client bypasses."""
        self.browser = APIClient(enforce_csrf_checks=True)
        self.credentials = {"email": self.admin.email, "password": self.password}

    def token(self):
        """Obtain the masked token associated with the browser's CSRF cookie."""
        response = self.browser.get("/api/csrf/", HTTP_ORIGIN=TRUSTED_ORIGIN)
        self.assertEqual(response.status_code, 200)
        self.assertIn("csrftoken", response.cookies)
        self.assertIn("no-store", response["Cache-Control"])
        return response.json()["csrf_token"]

    def test_login_requires_csrf_and_rotates_the_token(self):
        """Reject unprotected sign-in and invalidate the old token after successful login."""
        rejected = self.browser.post("/login/", self.credentials, format="json")
        self.assertEqual(rejected.status_code, 403)
        token = self.token()
        login = self.browser.post(
            "/login/", self.credentials, format="json", HTTP_X_CSRFTOKEN=token,
            HTTP_ORIGIN=TRUSTED_ORIGIN,
        )
        self.assertEqual(login.status_code, 200)
        self.assertIn("access_token", login.cookies)
        stale = self.browser.post(
            "/api/categories/", {"name": "Stale"}, format="json", HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(stale.status_code, 403)
        self.assertEqual(stale.json()["code"], "csrf_failed")

    def test_protected_write_needs_both_the_session_and_a_trusted_origin(self):
        """Do not let a cross-origin write through even when it has the correct cookies and header."""
        self.assertEqual(self.browser.post(
            "/login/", self.credentials, format="json", HTTP_X_CSRFTOKEN=self.token(),
        ).status_code, 200)
        token = self.token()
        payload = {"name": "New kits"}
        missing = self.browser.post("/api/categories/", payload, format="json")
        self.assertEqual(missing.status_code, 403)
        foreign = self.browser.post(
            "/api/categories/", payload, format="json", HTTP_X_CSRFTOKEN=token,
            HTTP_ORIGIN="https://untrusted.example.test",
        )
        self.assertEqual(foreign.status_code, 403)
        self.assertNotIn("Access-Control-Allow-Origin", foreign)
        self.assertFalse(Category.objects.filter(name="New kits").exists())
        write = self.browser.post(
            "/api/categories/", payload, format="json", HTTP_X_CSRFTOKEN=token,
            HTTP_ORIGIN=TRUSTED_ORIGIN,
        )
        self.assertEqual(write.status_code, 201)
        self.assertEqual(write["Access-Control-Allow-Origin"], TRUSTED_ORIGIN)

    def test_refresh_and_logout_require_csrf(self):
        """Protect operations that use the refresh cookie without an access token."""
        self.assertEqual(self.browser.post(
            "/login/", self.credentials, format="json", HTTP_X_CSRFTOKEN=self.token(),
        ).status_code, 200)
        token = self.token()
        self.browser.cookies.pop("access_token")
        for path in ("/token/refresh/", "/token/logout/"):
            with self.subTest(path=path):
                self.assertEqual(self.browser.post(path).status_code, 403)
                response = self.browser.post(path, HTTP_X_CSRFTOKEN=token)
                self.assertEqual(response.status_code, 200)

    def test_cors_preflight_allows_credentials_only_for_the_configured_origin(self):
        """Permit the CSRF header from the trusted frontend without allowing arbitrary origins."""
        for origin in (TRUSTED_ORIGIN, "https://untrusted.example.test"):
            with self.subTest(origin=origin):
                response = self.browser.options(
                    "/api/categories/", HTTP_ORIGIN=origin,
                    HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
                    HTTP_ACCESS_CONTROL_REQUEST_HEADERS="content-type,x-csrftoken",
                )
                if origin == TRUSTED_ORIGIN:
                    self.assertEqual(response["Access-Control-Allow-Origin"], origin)
                    self.assertEqual(response["Access-Control-Allow-Credentials"], "true")
                    self.assertIn("x-csrftoken", response["Access-Control-Allow-Headers"].lower())
                else:
                    self.assertNotIn("Access-Control-Allow-Origin", response)

        browser_page = self.browser.get("/admin/login/", HTTP_ORIGIN=TRUSTED_ORIGIN)
        self.assertNotIn("Access-Control-Allow-Origin", browser_page)

    def test_rejected_refresh_expires_both_session_cookies(self):
        """Clear stale cookies only after a CSRF-validated request reaches refresh."""
        access = settings.AUTH_COOKIE_ACCESS
        refresh = settings.AUTH_COOKIE_REFRESH
        for refresh_value in (None, "expired-or-invalid"):
            with self.subTest(refresh_value=refresh_value):
                self.browser.cookies[access] = "stale-access"
                self.browser.cookies.pop(refresh, None)
                if refresh_value is not None:
                    self.browser.cookies[refresh] = refresh_value
                token = self.token()
                blocked = self.browser.post("/token/refresh/")
                self.assertEqual(blocked.status_code, 403)
                self.assertNotIn(access, blocked.cookies)
                self.assertNotIn(refresh, blocked.cookies)

                rejected = self.browser.post("/token/refresh/", HTTP_X_CSRFTOKEN=token)
                self.assertEqual(rejected.status_code, 401)
                for name, path in ((access, "/"), (refresh, settings.AUTH_COOKIE_REFRESH_PATH)):
                    cookie = rejected.cookies[name]
                    self.assertEqual(cookie.value, "")
                    self.assertEqual(cookie["max-age"], 0)
                    self.assertEqual(cookie["path"], path)

                login = self.browser.post(
                    "/login/", self.credentials, format="json", HTTP_X_CSRFTOKEN=token,
                )
                self.assertEqual(login.status_code, 200)
                self.assertTrue(login.cookies[access].value)
                self.assertTrue(login.cookies[refresh].value)
