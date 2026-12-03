# Store workspace handbook

Sign in with an administrator account. Start in **Overview** to see store activity. Use the navigation to manage catalog items, inventory, accounts, and sales records. Search and filters narrow down long lists.

| I want to… | Go to |
| --- | --- |
| Reply to a shopper or message a colleague | **Messages** |
| Review new messages and stock alerts | **Notifications**, using the bell |
| Rename a category, add a product variant, or upload jersey and boot photos | **Catalog** |
| See available units or record a stock correction | **Inventory** |
| Check the status of a purchase | **Orders**, **Payments**, or **Receipts** |

[Messages and notifications](communication.md) · [Backend handbook](/official-docs/)

## Get a store ready to take orders

1. Create the categories and sizes you use, then add products and their variants in **Catalog**. Choose relationship values from the named pickers.
2. Open **Inventory** and use **Adjust** for each variant you want available. Record a reason so the movement is traceable. A checkout hold reduces available units while the on-hand count stays the same.
3. Use **Accounts** to find and manage administrators and customers. Check the account's verification and active status when helping someone with access.
4. Check the order status in **Orders**, the simulated outcome in **Payments**, and the resulting receipt in **Receipts**. The overview labels simulated revenue separately from store counts.

In **Catalog → Products**, use the photo button beside a product to upload JPEG, PNG, or WebP images, choose the main storefront photo, or remove an old one. Add an image description so shoppers using a screen reader can identify the item.

## Frontend development

From `frontend/`, use `npm ci`, `npm run dev`, and `npm test`. Vite proxies HTTP and WebSockets to the backend address configured by `JERSEY_BACKEND_URL`, which defaults to `http://127.0.0.1:8000`. Start the backend with an ASGI server to test live updates.

`npm run build` writes the workspace to Django's `backend/static/dist/`. From the repository root, run `python -m mkdocs build --strict --config-file frontend/mkdocs.yml` with the backend Python environment active. Django serves the build in `backend/static/frontend-docs/` at `/frontend-docs/`.
