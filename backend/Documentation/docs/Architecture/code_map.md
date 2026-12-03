# Where to make changes

Paths below are relative to `backend/`. When a row lists bare filenames, they are in the same app directory as the preceding full path. Start with the route or behavior you want to change, then follow the row from HTTP contract to the rule and its tests.

| Change | Route and API contract | Rules and storage | Regression coverage |
| --- | --- | --- | --- |
| Login, refresh, logout | `apps/home/urls.py`, `views.py`, `serializer.py` | `apps/home/authentication.py`, `service.py`, `backend/settings/base.py` | `apps/home/tests.py` |
| Email verification or password reset | `apps/users/urls.py`, `email_verification_views.py`, `password_reset_views.py`, `serializer.py` | `apps/users/email_verification_service.py`, `password_reset_service.py`, `models.py` | `apps/users/tests.py`, `apps/home/tests.py` |
| Account management or own profile | `apps/users/urls.py`, `views.py`, `serializer.py` | `apps/users/service.py`, `repository.py`, `permissions.py`, `models.py` | `apps/users/tests.py` |
| Category, product, size, or variant endpoint | `apps/catalog/urls.py`, `views.py`, `serializer.py` | `apps/catalog/services.py`, `repository.py`, `models.py` | `apps/catalog/tests.py` |
| Availability, stock count, or adjustment | `apps/inventory/urls.py`, `views.py`, `serializer.py` | `apps/inventory/repository.py`, `service.py`, `models.py` | `apps/inventory/tests.py` |
| Cart, order details, and receipts | `apps/orders/urls.py`, `views.py`, `serializer.py` | `apps/orders/service.py`, `models.py` | `apps/checkout/tests.py` |
| Checkout transitions and stock holds | `apps/checkout/urls.py`, `views.py`, `serializer.py` | `apps/checkout/service.py`, `apps/inventory/reservations.py` | `apps/checkout/tests.py`, `apps/inventory/tests.py` |
| Mock payment behavior | `apps/checkout/views.py`, `serializer.py` | `apps/payments/service.py`, `models.py`; local toggle in `backend/settings/local.py` | `apps/checkout/tests.py` |
| Bootstrap administrator | `apps/users/management/commands/seed_superuser.py` | `apps/users/managers.py` creates the hashed account. | `apps/users/tests.py` |
| Admin lists and detail screens | Model app's `admin.py` | `backend/admin.py` holds the shared read-only form policy. | Django system check and operator smoke tests |
| Shared session and customer response schemas | `backend/api.py` | Used by Home, Users, Orders, and Checkout. | Strict schema validation |
| API tags, status codes, and request or response shapes | Affected action's `extend_schema` annotation and serializer | Shared schema ordering is in `backend/settings/base.py`. Regenerate `schema.yml`. | Strict schema validation and [endpoint reference](../reference/endpoints.md) |
| Environment behavior | `backend/settings/base.py`, `local.py`, `prod.py` | See [settings and deployment](../Getting%20Started/settings.md). | System checks under each settings module |

When a write changes, amend the service that owns its data and the corresponding test. When the request or response shape changes, update the serializer and schema annotation before regenerating the OpenAPI reference.