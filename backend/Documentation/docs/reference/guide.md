# API and session guide

Open the [Swagger reference](swagger.html) for the reviewed contract or download the [OpenAPI document](openapi.yml). Start Django on the same host before sending requests.

## Sign in and use a session

1. Send `POST /login/` with an email and password. The account must be active and verified.
2. Keep the returned cookies. The access cookie authenticates protected API requests. The refresh cookie is used by session endpoints.
3. Send `POST /token/refresh/` with the refresh cookie to get a new access token and a rotated refresh token. A `401` clears both JWT cookies and requires a fresh sign-in.
4. Send `POST /token/logout/` with the refresh cookie to blacklist it and clear both cookies.

| Cookie | Configured lifetime | How it is used |
| --- | --- | --- |
| `access_token` | 15 minutes | Authenticates protected API requests. |
| `refresh_token` | 1 day | Refreshes or ends a session. Old refresh tokens are blacklisted on rotation. |

Both cookies use `HttpOnly`, `SameSite=Lax`, and path `/`. Local HTTP development leaves Secure off. Production requires Secure cookies for both login and refresh. Logout revokes the refresh token. A copy of an otherwise valid access token can still authenticate until it expires, unless the account is inactive.

For local PowerShell testing, replace the placeholders and use one cookie jar. Refresh the CSRF token after sign-in because Django rotates its cookie.

```powershell
$base = 'http://127.0.0.1:8000'
$jar = Join-Path ([IO.Path]::GetTempPath()) 'jersey-local-cookies.txt'
$login = @{ email = 'admin@example.test'; password = '<local password>' } | ConvertTo-Json -Compress
$csrf = (curl.exe -sS -b $jar -c $jar "$base/api/csrf/" | ConvertFrom-Json).csrf_token
$login | curl.exe -sS -b $jar -c $jar -H "X-CSRFToken: $csrf" -H 'Content-Type: application/json' --data-binary '@-' "$base/login/"
$csrf = (curl.exe -sS -b $jar -c $jar "$base/api/csrf/" | ConvertFrom-Json).csrf_token
curl.exe -sS -b $jar "$base/api/users/admin/"
curl.exe -sS -b $jar -c $jar -H "X-CSRFToken: $csrf" -X POST "$base/token/refresh/"
curl.exe -sS -b $jar -c $jar -H "X-CSRFToken: $csrf" -X POST "$base/token/logout/"
```

For Swagger writes, open `GET /api/csrf/`, execute it, and copy the returned `csrf_token` into the operation's `X-CSRFToken` header field. Use the same browser origin for both requests and obtain a new token after login. The browser sends the matching HttpOnly cookies automatically. See [browser security](../Architecture/browser_security.md) for cross-origin setup.

## Verify an email address

New managed accounts start with an unverified address. Verification is requested explicitly.

1. Send `POST /api/users/email-verification/` with `{"email":"customer@example.test"}`. Every valid address receives HTTP 202. Only an active, unverified account is eligible for a message.
2. Read `uid` and `token` from the delivered link. Send them as JSON to `POST /api/users/email-verification/confirm/`. Confirmation returns 200, marks the address verified, and allows the account to sign in with its password. Invalid, expired, or reused tokens return 400.

Verification uses the same configured Django mail backend and sender as password reset. With the current console backend, the message appears in Django's output. Verification and password reset use different token signing purposes. The confirmation endpoint accepts POST, so a client must submit the link values.

## Recover a password

1. Send `POST /password-reset/` with `{"email":"customer@example.test"}`. Every valid email receives the same HTTP 202 acknowledgement. Only an active account with a usable password receives a reset message.
2. Read `uid` and `token` from the emailed link. Submit both values and `new_password` as JSON in `POST /password-reset/confirm/`. The link carries the confirmation inputs. The confirmation API accepts POST.
3. Sign in with the replacement password. Confirmation returns 400 for an invalid, expired, or used token or a password that fails validation. Successful confirmation saves a new password hash and consumes the token.

The configured mail backend controls delivery. The default console backend writes reset emails to the Django process output. In local development, read the link there. Password reset leaves existing JWT cookies governed by the normal expiration, rotation, and blacklist rules.

## Read your own profile

Send `GET /api/users/me/` with the access cookie. Administrators and customers receive the same response fields. They include account ID, email, first and last names, phone number, role, and activation state. The authenticated account determines the profile returned. Missing or invalid authentication returns 401.

## Common response shapes

| Status | Shape | Client action |
| --- | --- | --- |
| 200 or 201 | A resource, collection, or `{"detail":"…"}` | Use the returned data. Checkout start and inventory adjustment use 201 for creation and 200 for an identical retry. |
| 202 | `{"detail":"…"}` | Verification and reset requests acknowledge a valid email without disclosing whether an account exists. |
| 204 | Empty body | Treat the delete as complete and skip JSON parsing. |
| 400 | Field errors or `detail` | Show validation feedback next to the submitted fields. |
| 401 | `detail` | Sign in or refresh the session as appropriate. A rejected cookie can also cause 401 on a public route. |
| 403 | `detail` | The role cannot perform this action, or Django rejected CSRF protection. The latter includes code csrf_failed. |
| 404 | `detail` | The record is missing, hidden, or owned by another customer. An empty product collection also returns 404. |
| 409 | `detail` | Refresh the data before retrying. A duplicate, protected reference, expired hold, or insufficient stock can cause a conflict. |
| 503 | `detail` | Mock checkout is disabled in this deployment. |

```json
{"quantity":["Ensure this value is greater than or equal to 0."]}
```

A field error can contain multiple messages. Domain conflicts and permission denials typically use a top-level `detail` string. Token confirmation errors may return a list inside `detail`. Use the HTTP status and field keys for program logic.

Catalog lists return plain arrays by default and a page envelope when page or page_size is supplied. Backoffice collections always return a page envelope. Administrator and customer management lists use `count`, `next`, `previous`, and `results`. Order details return a single resource with nested `lines`.

## Schema sources

The live OpenAPI API and built-in Swagger read the current DRF routes and annotations. The [handbook Swagger](swagger.html) uses the matching checked-in schema. The frontend page, handbook assets, and Django admin are documented in the handbook as browser entry points.

From `backend/`, rebuild the API schema and handbook after changing routes, permissions, serializers, or responses.

```powershell
python manage.py spectacular --file schema.yml --validate --fail-on-warn
Copy-Item schema.yml Documentation/docs/reference/openapi.yml
python -m mkdocs build --strict --config-file Documentation/mkdocs.yml
```

Update the compact [endpoint tables](endpoints.md) when the contract changes.
