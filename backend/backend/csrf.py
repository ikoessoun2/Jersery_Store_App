"""Apply Django's CSRF protection to the cookie-authenticated API."""

from django.http import JsonResponse
from django.middleware.csrf import CsrfViewMiddleware
from django.views.csrf import csrf_failure as django_csrf_failure


CORS_PATHS = r"^/(?:api/|login/|token/|password-reset/)"

EXTERNAL_METHODS = {"post", "put", "patch", "delete"}


def is_cookie_api(path):
    """Identify browser API requests while leaving Django's HTML views alone."""
    return path.startswith(("/api/", "/login/", "/token/", "/password-reset/"))


def csrf_required_view(request, *args, **kwargs):
    """Give the middleware a non-exempt callback without replacing the API view."""
    raise RuntimeError("The CSRF marker must never be dispatched.")


class CookieApiCsrfMiddleware(CsrfViewMiddleware):
    """Require CSRF checks even for DRF callbacks marked exempt by default."""

    def process_view(self, request, callback, callback_args, callback_kwargs):
        """Use normal token, origin, and HTTPS referer checks for every API write."""
        if is_cookie_api(request.path_info) and getattr(callback, "csrf_exempt", False):
            callback = csrf_required_view
        return super().process_view(request, callback, callback_args, callback_kwargs)


def csrf_failure(request, reason=""):
    """Respond with actionable JSON for the SPA and keep Django's HTML error elsewhere."""
    if is_cookie_api(request.path_info):
        return JsonResponse(
            {"code": "csrf_failed", "detail": "This request could not be verified. Refresh the page and try again."},
            status=403,
        )
    return django_csrf_failure(request, reason)


def document_cookie_csrf(result, generator, request, public):
    """Describe the shared CSRF header and rejection on each unsafe operation."""
    for path, operations in result["paths"].items():
        if not is_cookie_api(path):
            continue
        for method, operation in operations.items():
            if method not in EXTERNAL_METHODS:
                continue
            operation.setdefault("parameters", []).append({
                "name": "X-CSRFToken", "in": "header", "required": True,
                "schema": {"type": "string"},
                "description": "Masked token from GET /api/csrf/ with the matching browser cookie.",
            })
            rejected = operation.setdefault("responses", {}).setdefault("403", {
                "description": "Missing or invalid CSRF token, or an untrusted request origin.",
            })
            if "CSRF" not in rejected["description"]:
                rejected["description"] += " Missing or invalid CSRF protection also returns 403."
    return result
