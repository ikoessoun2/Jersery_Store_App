# Backend test suite

From `backend/`, with the virtual environment active and PostgreSQL running:

```powershell
python manage.py test --noinput
```

Django creates a separate test database. The configured PostgreSQL role needs permission to create it. Run discovery from `backend/`; invoking `backend/manage.py test` from the repository root without a test label can discover zero tests.

| Suite | Tests | Current coverage |
| --- | ---: | --- |
| `apps.home.tests` | 45 | [Login, access-cookie authentication, refresh, and logout](login_authentication_security_tests.md). Includes eight [session and profile acceptance tests](session_acceptance.md). |
| `apps.catalog.tests` | 26 | Category, product, and size API behavior, plus [catalog write permissions](permission_acceptance.md). |
| `apps.users.tests` | 24 | [Account management](user_creation_tests.md) and [account permissions](permission_acceptance.md). |
| **Total** | **95** | |

Latest local run passed 92 of 95 tests. Three catalog write-permission methods remain red, with 34 failed subtests across them.

## Catalog coverage

| Resource | Cases exercised |
| --- | --- |
| Categories | List, retrieve, create, update, and delete. Missing category lookup and update, and duplicate category name on creation. |
| Products | List, retrieve, create, patch, and delete. Missing product lookup and update, and creation with a missing category. |
| Sizes | List, retrieve, create, replace, and patch. Duplicate and empty size names. |

Product variants are exercised in the catalog write-permission matrix. Dedicated variant behavior, image, and inventory suites are still pending. The account permission suite covers guest and customer denials, profile ownership, and read-only profile behavior.
