# Backend test suite

From `backend/`, with the virtual environment active and PostgreSQL running:

```powershell
python manage.py test --noinput
```

Django creates a separate test database. The configured PostgreSQL role needs permission to create it. Run discovery from `backend/`; invoking `backend/manage.py test` from the repository root without a test label can discover zero tests.

| Suite | Tests | Current coverage |
| --- | ---: | --- |
| `apps.home.tests` | 45 | [Login, access-cookie authentication, refresh, and logout](login_authentication_security_tests.md). Includes eight [session and profile acceptance tests](session_acceptance.md). |
| `apps.catalog.tests` | 44 | [Catalog behavior](catalog_acceptance.md) and [catalog write permissions](permission_acceptance.md). |
| `apps.users.tests` | 28 | [Account management](user_creation_tests.md) and [account permissions](permission_acceptance.md). |
| `apps.inventory.tests` | 14 | [Inventory availability, adjustments, permissions, and concurrency](inventory_acceptance.md). |
| `apps.checkout.tests` | 8 | [Cart and mock checkout](../Architecture/checkout.md), including retries, failure handling, and order ownership. |
| `apps.backoffice.tests` | 6 | Dashboard metrics, administrative access, search, pagination, and filters. |
| `apps.home.test_browser_security` | 4 | CSRF-protected login, refresh, logout and writes, plus trusted-origin CORS preflights. |
| **Total** | **149** | |

Latest local run passed all 149 backend tests. The administrative frontend also has nine Playwright browser tests.

## Catalog coverage

| Resource | Cases exercised |
| --- | --- |
| Categories | List, retrieve, create, update, and delete. Missing category lookup and update, and duplicate category name on creation. |
| Products | List, retrieve, create, patch, and delete. Missing product lookup and update, and creation with a missing category. |
| Sizes | List, retrieve, create, replace, and patch. Duplicate and empty size names. |

Variant behavior and inventory protection are exercised in the catalog acceptance suite. Images are outside the catalog acceptance scope. The dedicated inventory suite covers the stock API. The account permission suite covers guest and customer denials, profile ownership, and read-only profile behavior.
