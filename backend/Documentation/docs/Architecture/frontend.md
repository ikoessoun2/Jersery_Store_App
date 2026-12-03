# Administrative frontend

The React workspace is served by Django from the build in `static/dist/`. Sign in with a verified administrator account. The application uses HttpOnly session cookies, CSRF-protected writes, and TanStack Query for server data. An empty dashboard links to each setup step. Catalog relationships are found and filtered by name.

| Workflow | What the operator can do |
| --- | --- |
| Overview | Review simulated revenue by currency, checkout and paid orders, active products and variants, customers, available units, low and empty stock, and seven days of UTC activity. |
| Catalog | Search, filter, and page categories, products, sizes, and variants. Create, edit, and delete them. |
| Inventory | Search and filter variant stock. Record signed adjustments and inspect how many units are reserved or available. |
| Accounts | Search and filter customers or administrators, manage activation, and request verification email. |
| Orders, payments, and receipts | Search operational records and inspect order or receipt details. Payment outcomes are simulated. |

## Run and verify

Start Django with the ASGI command in [local setup](../Getting%20Started/installation.md). From `frontend/`, run `npm ci` and `npm run dev`. Vite proxies HTTP and WebSockets to Django on port 8000. For the Django-served build, run `npm run build` in `frontend/` and visit the Django root URL. Open the [workspace handbook](/frontend-docs/) for operator workflows or the [communication reference](communication.md) for REST and WebSocket contracts.

```mermaid
flowchart LR
    Shell["Hash routes and session gate"] --> Page["Dashboard or directory"]
    Page --> Query["TanStack Query"]
    Query --> Client["Cookie API client"]
    Client --> Django["Django and PostgreSQL"]
    Django --> Rows["Page or KPI response"]
```

Search and filters run before pagination. A catalog request without `page` or `page_size` still returns the legacy array. Backoffice and account collections return a page envelope.

| Change | First files to inspect |
| --- | --- |
| Authentication or cookie refresh | `frontend/src/api/api.ts`, `frontend/src/components/Layouts/MainLayout.tsx` |
| Shared list behavior | `frontend/src/components/DirectoryPanel.tsx`, `frontend/src/components/useDirectory.ts` |
| Metrics or reporting | `frontend/src/pages/HomePage.tsx`, `backend/apps/backoffice/service.py` |
| Backoffice filters or permissions | `backend/apps/backoffice/views.py`, `backend/apps/backoffice/filters.py` |

The browser suite runs with `npm test` from `frontend/`. See the repository's `frontend/README.md` for browser setup, the directory map, and test coverage. See [endpoints and responses](../reference/endpoints.md) for backend contracts.
