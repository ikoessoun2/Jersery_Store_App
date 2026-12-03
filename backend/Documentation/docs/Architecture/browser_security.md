# Browser authentication and request protection

JWT cookies identify the signed-in account. Django also checks a CSRF token on every unsafe API request, including sign-in, refresh, sign-out, and the account email flows. CORS controls which other websites can read credentialed API responses.

| Component | What it does |
| --- | --- |
| JWT access cookie | Authenticates API requests and supplies the account's role. |
| JWT refresh cookie | Renews the session or revokes it at sign-out. |
| CSRF cookie and header | Django compares the browser's cookie to the masked token in `X-CSRFToken`. It also validates the request origin or HTTPS referer. |
| CORS allowlist | Allows credentials and preflight only for configured frontend origins on the JSON API routes. Django admin is outside this CORS scope. |

```mermaid
sequenceDiagram
    participant UI as Admin workspace
    participant API as Django
    UI->>API: GET /api/csrf/
    API-->>UI: Masked token and HttpOnly CSRF cookie
    UI->>API: POST /login/ with X-CSRFToken
    API-->>UI: JWT cookies and a rotated CSRF cookie
    UI->>API: GET /api/csrf/
    API-->>UI: Masked token for the new cookie
    UI->>API: POST mutation with JWT cookies and X-CSRFToken
    API-->>UI: Success, or 403 if CSRF or permissions fail
```

| Client situation | Action |
| --- | --- |
| Django serves both frontend and API | Keep the same origin. Extra allowed origins are unnecessary. |
| Vite development | The proxy keeps cookie requests on the app's origin. The local settings also trust explicit localhost and 127.0.0.1 origins on port 5173. |
| Separate HTTPS frontend | Add its exact origin to both the production CORS and CSRF lists. Use `credentials: 'include'`. If the frontend is on a different site, use `DJANGO_API_COOKIE_SAMESITE=None` and confirm the target browser permits the cookies. Same-site deployment avoids third-party cookie restrictions. |
| API receives `403` with `code: csrf_failed` | Fetch a fresh token and retry once. A role-related 403 has no `csrf_failed` code and must not be retried that way. |
| Refresh receives `401` | Django expires both JWT cookies. The workspace returns to sign-in and drops cached account data. |

The token response is marked `no-store`. The SPA keeps it in memory and invalidates its copy after sign-in. Django also serves the admin HTML with `no-store` so a reload picks up the asset filenames from the latest build. See [endpoint examples](../reference/guide.md) and [deployment settings](../Getting%20Started/settings.md).
