# System architecture

Django routes requests to three entry points. The root route reads the compiled frontend index. The documentation route serves the MkDocs build from disk. Django REST Framework handles JSON API requests.

| Part | Responsibility |
| --- | --- |
| Home and sessions | Serve the frontend and handbook. Check login credentials and issue, rotate, or revoke JWT cookies. |
| Catalog | Organize products by category. Connect variants to products and sizes. Keep image metadata with the product. |
| Users | Store identity, role, verification, and activation state. Handle password recovery. Provide separate managed collections for administrators and customers and a read-only profile for the signed-in account. |
| Inventory | Expose stock availability, administrator counts, and auditable changes to stock per variant. |
| Orders | Store customer carts, frozen order lines, and receipts. |
| Payments | Record simulated payment outcomes. |
| Checkout | Coordinate inventory holds, payments, order state, and receipts. |
| PostgreSQL | Persist data and enforce uniqueness and protected relationships. Store token blacklist records. |

## How an API request works

1. The URL router selects the view and action.
2. When enabled for the action, cookie authentication checks `access_token` and loads the user. A rejected supplied cookie can return 401 even on catalog routes whose permissions allow anonymous access.
3. Permissions decide whether the selected operation is available to the caller. Account management requires the administrator role.
4. The input serializer validates the payload. The view delegates account writes to a service and repository. Catalog actions use their own services and repositories.
5. PostgreSQL enforces constraints as data is saved. A response serializer turns stored data into JSON.

## Runtime configuration

Local commands use `backend.settings.local` by default. That configuration connects to PostgreSQL, enables Django debug mode, and permits credentialed requests from the local frontend origin. The production settings module disables debug mode. Both login and refresh use the environment cookie policy. See the [session guide](../reference/guide.md) for the current behavior.

The compiled frontend, Swagger UI assets, and MkDocs output are static files. Only the root view needs the frontend build. The API can be used independently.
