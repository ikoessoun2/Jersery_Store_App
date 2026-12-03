# API permissions

| Resource | Access enforced by the current code |
| --- | --- |
| Catalog categories, products, sizes, and product variants | Reads are public. Writes require a valid access cookie and the administrator role. |
| Variant availability | Public. |
| Exact stock and stock adjustments | Require the administrator role. |
| Administrator and customer management endpoints | An authenticated user with the `ADMINISTRATOR` role is required. |
| Cart, order, receipt, and checkout | Require an authenticated customer. Order and receipt lookups are scoped to their owner. |
| Own profile | Requires a valid access cookie for either role. |
| Email verification | Both routes accept anonymous requests. Confirmation requires a valid verification token. |
| Password reset | Request and confirmation accept anonymous requests. Confirmation requires a valid reset token. |
| CSRF bootstrap | Public. Returns a masked token and sets the matching cookie. |
| Login | Accepts email and password without requiring an existing session. |
| Token refresh | Validates the refresh cookie without requiring an access cookie. |
| Logout | Requires a valid refresh cookie. It blacklists that token and clears both session cookies. Missing or invalid refresh tokens return 401. |
| Official documentation | Public. |

The default REST Framework permission is `IsAuthenticated`. The catalog viewsets explicitly allow public reads and require the administrator role for writes.

Every unsafe API method requires a matching CSRF cookie and header. See [browser security](../Architecture/browser_security.md).

The default REST Framework authenticator reads the `access_token` cookie. Successful login sets both token cookies with `HttpOnly`, `SameSite=Lax`, and path `/`. The environment sets Secure for both login and refresh. Local HTTP development disables it and production enables it.
