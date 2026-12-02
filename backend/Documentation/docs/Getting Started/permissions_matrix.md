# API permissions

| Resource | Access enforced by the current code |
| --- | --- |
| Catalog categories, products, sizes, and product variants | The viewsets use `AllowAny` for reads and writes. |
| Administrator and customer management endpoints | An authenticated user with the `ADMINISTRATOR` role is required. |
| Own profile | Requires a valid access cookie for either role. |
| Password reset | Request and confirmation accept anonymous requests. Confirmation requires a valid reset token. |
| Login | Accepts email and password without requiring an existing session. |
| Token refresh | Validates the refresh cookie without requiring an access cookie. |
| Logout | Requires a valid refresh cookie. It blacklists that token and clears both session cookies. Missing or invalid refresh tokens return 401. |
| Official documentation | Public. |

The default REST Framework permission is `IsAuthenticated`. The catalog viewsets override it. The users app defines `IsAdministratorOrReadOnly`, but the catalog viewsets do not use it.

The default REST Framework authenticator reads the `access_token` cookie. Successful login sets both token cookies with `HttpOnly`, `SameSite=Lax`, and path `/`. Login currently sets `Secure` to false regardless of the settings module. Refresh sets `Secure` according to Django's `DEBUG` setting.
