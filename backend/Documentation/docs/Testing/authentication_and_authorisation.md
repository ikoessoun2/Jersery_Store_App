# Backend test suite

From `backend/`, with the virtual environment active and PostgreSQL running:

```powershell
python manage.py test --noinput
```

Django creates a separate test database. The configured PostgreSQL role needs permission to create it. Run discovery from `backend/`; invoking `backend/manage.py test` from the repository root without a test label can discover zero tests.

| Suite | Tests | Current coverage |
| --- | ---: | --- |
| `apps.home.tests` | 37 | [Login, access-cookie authentication, refresh, and logout](login_authentication_security_tests.md). |
| `apps.catalog.tests` | 23 | Category, product, and size API behavior. |
| `apps.users.tests` | 5 | [Administrator account creation](user_creation_tests.md). |
| **Total** | **65** | |

## Catalog coverage

| Resource | Cases exercised |
| --- | --- |
| Categories | List, retrieve, create, update, and delete. Missing category lookup and update, and duplicate category name on creation. |
| Products | List, retrieve, create, patch, and delete. Missing product lookup and update, and creation with a missing category. |
| Sizes | List, retrieve, create, replace, and patch. Duplicate and empty size names. |

The suite has no dedicated product variant, product image, or inventory tests. The protected-endpoint session tests use the administrator access-check route. They cover token authentication there, while the administrator creation tests exercise the creation flow with an authenticated administrator. There is no dedicated role-by-route authorization matrix in the suite.
