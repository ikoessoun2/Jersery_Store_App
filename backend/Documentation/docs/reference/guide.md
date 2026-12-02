# API and session guide

Open the [Swagger reference](swagger.html) for the reviewed contract or download the [OpenAPI document](openapi.yml). Start Django on the same host before sending requests.

## Sign in and use a session

1. Send `POST /login/` with an email and password. The account must be active and verified.
2. Keep the returned cookies. The access cookie authenticates protected API requests. The refresh cookie is used by session endpoints.
3. Send `POST /token/refresh/` with the refresh cookie to get a new access token and a rotated refresh token.
4. Send `POST /token/logout/` with the refresh cookie to blacklist it and clear both cookies.

| Cookie | Configured lifetime | How it is used |
| --- | --- | --- |
| `access_token` | 15 minutes | Authenticates protected API requests. |
| `refresh_token` | 1 day | Refreshes or ends a session. Old refresh tokens are blacklisted on rotation. |

Both cookies use `HttpOnly`, `SameSite=Lax`, and path `/`. Login currently leaves the Secure flag off. Refresh uses Secure when debug mode is off. Logout revokes the refresh token. A copy of an otherwise valid access token can still authenticate until it expires, unless the account is inactive.

For local PowerShell testing, use a cookie jar and disposable local credentials. Replace the placeholders before running.

```powershell
$base = 'http://127.0.0.1:8000'
$jar = Join-Path ([IO.Path]::GetTempPath()) 'jersey-local-cookies.txt'
$login = @{ email = 'admin@example.test'; password = '<local password>' } | ConvertTo-Json -Compress
$login | curl.exe -sS -c $jar -H 'Content-Type: application/json' --data-binary '@-' "$base/login/"
curl.exe -sS -b $jar "$base/api/users/admin/"
curl.exe -sS -b $jar -c $jar -X POST "$base/token/refresh/"
curl.exe -sS -b $jar -c $jar -X POST "$base/token/logout/"
```

Open Swagger on the same origin as the session cookies. The browser sends applicable cookies automatically. The Swagger authorization dialog cannot set HttpOnly cookies. The API uses trailing slashes on collection and detail URLs.

## Recover a password

1. Send `POST /password-reset/` with `{"email":"customer@example.test"}`. Every valid email receives the same HTTP 202 acknowledgement. Only an active account with a usable password receives a reset message.
2. Read `uid` and `token` from the emailed link. Submit both values and `new_password` as JSON in `POST /password-reset/confirm/`. The link carries the confirmation inputs. The confirmation API accepts POST.
3. Sign in with the replacement password. Confirmation returns 400 for an invalid, expired, or used token or a password that fails validation. Successful confirmation saves a new password hash and consumes the token.

The configured mail backend controls delivery. The default console backend writes reset emails to the Django process output. In local development, read the link there. Password reset leaves existing JWT cookies governed by the normal expiration, rotation, and blacklist rules.

## Read your own profile

Send `GET /api/users/me/` with the access cookie. Administrators and customers receive the same response fields. They include account ID, email, first and last names, phone number, role, and activation state. The authenticated account determines the profile returned. Missing or invalid authentication returns 401.

## Interpreting responses

| Status | Meaning in the current API |
| --- | --- |
| 400 | Request validation failed. Field errors may be keyed by field name. |
| 401 | Credentials, a required cookie, or a supplied invalid cookie prevented authentication. |
| 403 | An authenticated caller lacks the required role. |
| 404 | A resource is missing or outside the role-specific collection. The empty product list also uses 404. |
| 409 | A conflict, such as a duplicate account email or phone, or a referenced category that cannot be deleted. |

## Schema sources

The handbook Swagger page reads a reviewed copy of `backend/schema.yml`. It supplements the drf-spectacular output where automatic inference disagrees with the existing views. Django's `/api/schema/`, `/api/docs/swagger/`, and `/api/docs/redoc/` continue to use the live generator. Its inferred descriptions can differ from this reviewed reference.

Regenerate to a temporary file when inspecting code changes. Compare it with the reviewed schema before replacing any descriptions or corrections, then copy the reviewed schema into `Documentation/docs/reference/openapi.yml` and rebuild MkDocs. Both references include the password reset and own-profile endpoints.
