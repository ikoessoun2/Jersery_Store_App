# Implemented backend scope

## HTTP routes

| Path | Implemented behavior |
| --- | --- |
| `GET /` | Serves the compiled frontend index. |
| `GET /official-docs/` | Serves the generated documentation and its assets. |
| `POST /login/` | Checks email and password and issues access and refresh cookies. |
| `POST /token/refresh/` | Issues a new access cookie and rotates the refresh token. |
| POST /api/users/email-verification/ and POST /api/users/email-verification/confirm/ | Request a verification email and confirm ownership of an address. |
| `POST /password-reset/` | Acknowledge a reset request and send a token to an eligible account. |
| `POST /password-reset/confirm/` | Validate a reset token and replace the password. |
| `GET /api/users/me/` | Return the profile of the account identified by the access cookie. |
| `POST /token/logout/` | Requires a valid refresh cookie, blacklists its token, and clears both session cookies. |
| `/api/categories/` | List, retrieve, create, replace, patch, and delete categories. |
| `/api/products/` | List, retrieve, create, patch, and delete products. |
| `/api/sizes/` | List, retrieve, create, replace, patch, and delete sizes. |
| `/api/product-variants/` | List, retrieve, create, replace, patch, and delete variants. |
| `/api/users/admin/` | Administrators can list and create administrator accounts. |
| `/api/users/customer/` | Administrators can list and create customer accounts. |
| `GET`, `PATCH` on `/api/users/admin/{id}/` and `/api/users/customer/{id}/` | Retrieve an account, update contact details, or set its activation state. |
| GET /api/product-variants/{variant_id}/availability/ | Read whether an active variant has stock. |
| GET /api/inventory/{variant_id}/ | Read the exact on-hand count as an administrator. |
| POST /api/inventory/{variant_id}/adjustments/ | Record or replay an administrator stock adjustment. |
| /api/orders/ and /api/checkout/ subroutes | Customer cart, order, receipt, and local mock payment workflow. See [Cart and checkout](checkout.md) for individual routes. |
| `GET /api/csrf/` | Get the masked token and cookie required before an API write. |
| `/api/admin/` | Administrator metrics and searchable stock, order, payment, and receipt lists. |
| `/admin/` | Django admin site. |
| `/api/schema/`, `/api/docs/swagger/`, `/api/docs/redoc/` | Generated OpenAPI schema and reference interfaces. |

Catalog list and create actions use the collection URLs above. Retrieve, update, and delete actions use the corresponding detail URL with a resource ID.

## Data models and routing boundaries

- Products belong to categories. Categories and products use a soft-delete flag. A category with associated products cannot be deleted through the catalog service.
- A variant has a unique SKU and a price. The database allows one variant per product and size pair.
- Product images have a database constraint allowing at most one primary image per product. The image viewset is defined without a router registration.
- Inventory tracks on-hand quantity per variant and records a history of administrator adjustments. Stock changes are atomic.
- An account ID resolves only in the collection that matches its role. Deactivation keeps the account in storage and blocks existing access cookies, refresh requests, and new logins while the account is inactive.
