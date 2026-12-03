# Jersey Store admin frontend

React, TypeScript, TanStack Router, and TanStack Query power the operator workspace. Django authenticates browser sessions with HttpOnly cookies, checks a CSRF header on writes, and enforces administrator permissions. The API client handles the token exchange.

## Run locally

| Task | Command and directory |
| --- | --- |
| Start Django | In `backend/`, run `python manage.py migrate` and `python -m uvicorn backend.asgi:application --port 8000 --reload`. |
| Create an administrator | Run `python manage.py seed_superuser --help` in `backend/`. Verify its email before API sign-in. Local verification mail appears in the Django terminal. |
| Start the UI | In `frontend/`, run `npm ci` and `npm run dev`. Vite proxies session and API routes to `http://127.0.0.1:8000`. |
| Build for Django | In `frontend/`, run `npm run build`. Vite writes to `backend/static/dist/`. Open Django's root URL to use the build. |
| Build the workspace handbook | From the repository root with the backend environment active, run `python -m mkdocs build --strict --config-file frontend/mkdocs.yml`. Django serves the result at `/frontend-docs/`. |

Set `JERSEY_BACKEND_URL` before launching Vite if Django runs elsewhere. Hash routes such as `/#/inventory` allow direct links and reloads through Django's root route.

## Operator workflows

| Page | Actions and filters | API |
| --- | --- | --- |
| Overview | View simulated revenue, checkout and paid orders, active products and variants, customers, available units, stock risk, and seven-day activity. | `/api/admin/dashboard/` |
| Catalog | Create, edit, and delete categories, products, sizes, and variants. Search by name, description, or SKU as appropriate. Choose categories, products, and sizes by name in forms and filters. | `/api/categories/`, `/api/products/`, `/api/sizes/`, `/api/product-variants/` |
| Inventory | Search SKU, product, or size. Filter by availability. Inspect on-hand and reserved quantities and record a signed adjustment with a reason. | `/api/admin/inventory/`, `/api/inventory/{variant_id}/adjustments/` |
| Accounts | Create, edit, activate, or deactivate customers and administrators. Request verification. Filter by activation and email-verification status. | `/api/users/{customer or admin}/`, `/api/users/email-verification/` |
| Orders | Search checkout records and filter status. Inspect frozen prices, line items, and receipt references. | `/api/admin/orders/` |
| Payments | Search simulator records and filter by outcome. | `/api/admin/payments/` |
| Receipts | Search by ID, order, payment reference, or customer email. Inspect receipt details and line items. | `/api/admin/receipts/` |
| Messages | Reply in the support inbox or start a private chat by choosing a colleague by name. | `/api/communication/conversations/`, `/api/communication/direct/` |
| Notifications | Show unread messages and stock alerts, open the related record, and manage personal read status. | `/api/communication/notifications/`, `/ws/communication/` |

The Overview setup guide links to the next actions for a new store. Help icons explain unfamiliar fields in place. Administrative directories send search and filter inputs to Django and request 20 rows per page. Search and filter changes return to page one. For a stock adjustment with an uncertain result, retry from the same dialog to reuse its key. Protected deletes display the server's conflict and leave the row visible. Orders, payments, and receipts are read-only in this workspace.

Simulated revenue sums approved mock payments by currency. Order counts exclude editable carts. The chart reports UTC creation dates for checkout records and approval dates for simulated payments. Available stock subtracts live reservations. Low stock means one to five available units.

## Where to change things

| Concern | Source |
| --- | --- |
| Session and HTTP requests | `src/api/api.ts`, `src/components/Layouts/MainLayout.tsx`, `src/pages/AuthPage.tsx` |
| Routes and page shell | `src/routes/`, `src/app/main.tsx`, `src/components/Layouts/` |
| Search, filters, and pagination | `src/components/DirectoryPanel.tsx`, `src/components/useDirectory.ts` |
| Catalog and account forms | `src/features/` |
| KPIs, stock, and commerce inspection | `src/pages/HomePage.tsx`, `InventoryPage.tsx`, `OperationsPage.tsx` |
| Styles and responsive layout | `src/app/index.css` |

## Browser tests

```powershell
npx playwright install chromium
npm test
npm run lint
npm run build
```

Set `PLAYWRIGHT_CHROMIUM_PATH` to use a compatible installed Chromium browser. Playwright serves Vite on port 5174 and intercepts API responses, so these tests need no database. They cover sign-in and logout, KPI rendering, customer denial, catalog search and pagination, creation and protected deletion feedback, stock retry keys, receipt details, mobile filters, first-run catalog guidance, and retry after a CSRF rejection. Add or update a browser test first when changing an operator workflow. Run Django tests separately for real permissions, filters, and metrics.
