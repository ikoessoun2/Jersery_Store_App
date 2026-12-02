# Implemented backend scope

## HTTP routes

| Path | Implemented behavior |
| --- | --- |
| `GET /` | Serves the compiled frontend index. |
| `GET /official-docs/` | Serves the generated documentation and its assets. |
| `POST /login/` | Checks email and password and issues access and refresh cookies. |
| `POST /token/refresh/` | Issues a new access cookie and rotates the refresh token. |
| `POST /token/logout/` | Requires a valid refresh cookie, blacklists its token, and clears both session cookies. |
| `/api/categories/` | List, retrieve, create, replace, patch, and delete categories. |
| `/api/products/` | List, retrieve, create, patch, and delete products. |
| `/api/sizes/` | List, retrieve, create, replace, patch, and delete sizes. |
| `/api/product-variants/` | List, retrieve, create, replace, patch, and delete variants. |
| `GET /api/users/admin/` | Confirms administrator access. |
| `POST /api/users/admin/` | Creates an administrator. |
| `/admin/` | Django admin site. |
| `/api/schema/`, `/api/docs/swagger/`, `/api/docs/redoc/` | Generated OpenAPI schema and reference interfaces. |

Catalog list and create actions use the collection URLs above. Retrieve, update, and delete actions use the corresponding detail URL with a resource ID.

## Data models and routing boundaries

- Products belong to categories. Categories and products use a soft-delete flag. A category with associated products cannot be deleted through the catalog service.
- A variant has a unique SKU and a price. The database allows one variant per product and size pair.
- Product images have a database constraint allowing at most one primary image per product. The image viewset is defined without a router registration.
- Inventory tracks quantity per variant through a one-to-one relationship. The inventory URL include is disabled.
- The router generates administrator detail routes. Their retrieve, update, and delete handlers are incomplete. The implemented administrator behaviors are the collection-level access check and creation.
