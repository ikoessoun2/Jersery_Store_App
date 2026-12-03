# Endpoint and response reference

Use the [Swagger reference](swagger.html) for request and response schemas. A trailing asterisk marks a required input. Query parameters are shown with a leading question mark.

Unsafe methods require X-CSRFToken and the matching cookie. See [browser security](../Architecture/browser_security.md).

## Authentication

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `GET /api/csrf/` | Get a browser CSRF token | Public | No body | 200 BrowserCsrfToken | — |
| `POST /login/` | Sign in | Public | `email`*, `password`* | 200 SessionDetail | 400, 401 |
| `POST /token/logout/` | Sign out | Refresh cookie | Cookie `refresh_token` | 200 SessionDetail | 401 |
| `POST /token/refresh/` | Refresh your session | Refresh cookie | Cookie `refresh_token` | 200 SessionDetail | 401 |

## Email Verification

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `POST /api/users/email-verification/` | Request an email verification message | Public | `email`* | 202 SessionDetail | 400 |
| `POST /api/users/email-verification/confirm/` | Confirm an email address | Public | `uid`*, `token`* | 200 SessionDetail | 400 |

## Password Recovery

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `POST /password-reset/` | Request a password reset | Public | `email`* | 202 SessionDetail | 400 |
| `POST /password-reset/confirm/` | Confirm a password reset | Public | `uid`*, `token`*, `new_password`* | 200 SessionDetail | 400 |

## My Account

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `GET /api/users/me/` | Read your own profile | Signed in | No body | 200 Account | 401 |

## Administrator Accounts

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `GET /api/users/admin/` | List accounts in this role | Administrator | `?email_is_verified`, `?is_active`, `?page`, `?page_size`, `?search` | 200 PaginatedAccountList | 401, 403 |
| `POST /api/users/admin/` | Create an account in this role | Administrator | `email`*, `first_name`*, `last_name`*, `phone_number`*, `password`* | 201 Account | 400, 401, 403, 409, 500 |
| `GET /api/users/admin/{id}/` | Retrieve an account in this role | Administrator | No body | 200 Account | 401, 403, 404 |
| `PATCH /api/users/admin/{id}/` | Update contact details or activation state | Administrator | `email`, `first_name`, `last_name`, `phone_number`, `is_active` | 200 Account | 400, 401, 403, 404, 409 |

## Customer Accounts

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `GET /api/users/customer/` | List accounts in this role | Administrator | `?email_is_verified`, `?is_active`, `?page`, `?page_size`, `?search` | 200 PaginatedAccountList | 401, 403 |
| `POST /api/users/customer/` | Create an account in this role | Administrator | `email`*, `first_name`*, `last_name`*, `phone_number`*, `password`* | 201 Account | 400, 401, 403, 409, 500 |
| `GET /api/users/customer/{id}/` | Retrieve an account in this role | Administrator | No body | 200 Account | 401, 403, 404 |
| `PATCH /api/users/customer/{id}/` | Update contact details or activation state | Administrator | `email`, `first_name`, `last_name`, `phone_number`, `is_active` | 200 Account | 400, 401, 403, 404, 409 |

## Catalog: Categories

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `GET /api/categories/` | Search and list public records | Public | `?page`, `?page_size`, `?search` | 200 PaginatedCategoryList | 401 |
| `POST /api/categories/` | Create a catalog record | Administrator | `name`*, `description` | 201 Category | 400, 401, 403, 409 |
| `GET /api/categories/{id}/` | Retrieve a public record | Public | No body | 200 Category | 401, 404 |
| `PUT /api/categories/{id}/` | Replace catalog fields | Administrator | `name`*, `description` | 200 Category | 400, 401, 403, 404, 409 |
| `PATCH /api/categories/{id}/` | Update supplied catalog fields | Administrator | `name`, `description` | 200 Category | 400, 401, 403, 404, 409 |
| `DELETE /api/categories/{id}/` | Delete a catalog record | Administrator | No body | 204 empty body | 401, 403, 404, 409 |

## Catalog: Products

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `GET /api/products/` | Search and list public records | Public | `?category`, `?page`, `?page_size`, `?search` | 200 PaginatedProductList | 401, 404 |
| `POST /api/products/` | Create a catalog record | Administrator | `category`*, `name`*, `description`* | 201 Product | 400, 401, 403, 404, 409 |
| `GET /api/products/{id}/` | Retrieve a public record | Public | No body | 200 Product | 401, 404 |
| `PATCH /api/products/{id}/` | Update supplied catalog fields | Administrator | `category`, `name`, `description` | 200 Product | 400, 401, 403, 404, 409 |
| `DELETE /api/products/{id}/` | Delete a catalog record | Administrator | No body | 204 empty body | 401, 403, 404, 409 |

## Catalog: Sizes

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `GET /api/sizes/` | Search and list public records | Public | `?page`, `?page_size`, `?search` | 200 PaginatedSizeList | 401 |
| `POST /api/sizes/` | Create a catalog record | Administrator | `name`* | 201 Size | 400, 401, 403, 409 |
| `GET /api/sizes/{id}/` | Retrieve a public record | Public | No body | 200 Size | 401, 404 |
| `PUT /api/sizes/{id}/` | Replace catalog fields | Administrator | `name`* | 200 Size | 400, 401, 403, 404, 409 |
| `PATCH /api/sizes/{id}/` | Update supplied catalog fields | Administrator | `name` | 200 Size | 400, 401, 403, 404, 409 |
| `DELETE /api/sizes/{id}/` | Delete a catalog record | Administrator | No body | 204 empty body | 401, 403, 404, 409 |

## Catalog: Variants

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `GET /api/product-variants/` | Search and list public records | Public | `?page`, `?page_size`, `?product`, `?search`, `?size` | 200 PaginatedProductVariantList | 401 |
| `POST /api/product-variants/` | Create a catalog record | Administrator | `product`*, `size`*, `sku`*, `price`* | 201 ProductVariant | 400, 401, 403, 409 |
| `GET /api/product-variants/{id}/` | Retrieve a public record | Public | No body | 200 ProductVariant | 401, 404 |
| `PUT /api/product-variants/{id}/` | Replace catalog fields | Administrator | `product`*, `size`*, `sku`*, `price`* | 200 ProductVariant | 400, 401, 403, 404, 409 |
| `PATCH /api/product-variants/{id}/` | Update supplied catalog fields | Administrator | `product`, `size`, `sku`, `price` | 200 ProductVariant | 400, 401, 403, 404, 409 |
| `DELETE /api/product-variants/{id}/` | Delete a catalog record | Administrator | No body | 204 empty body | 401, 403, 404, 409 |

## Inventory: Availability

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `GET /api/product-variants/{variant_id}/availability/` | Read public stock availability | Public | No body | 200 Availability | 401, 404 |

## Inventory: Stock Management

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `GET /api/inventory/{variant_id}/` | Read exact stock on hand | Administrator | No body | 200 Stock | 401, 403, 404 |
| `POST /api/inventory/{variant_id}/adjustments/` | Record an inventory adjustment | Administrator | `delta`*, `reason`*, `idempotency_key`* | 200 Adjustment, 201 Adjustment | 400, 401, 403, 404, 409 |

## Backoffice

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `GET /api/admin/dashboard/` | Read dashboard metrics | Administrator | No body | 200 Dashboard | 401, 403 |
| `GET /api/admin/inventory/` | Search and page stock positions | Administrator | `?page`, `?page_size`, `?search`, `?stock_status` | 200 PaginatedStaffStockList | 401, 403 |
| `GET /api/admin/orders/` | Search and page checkout orders | Administrator | `?page`, `?page_size`, `?search`, `?state` | 200 PaginatedStaffOrderList | 401, 403 |
| `GET /api/admin/payments/` | Search and page simulated payments | Administrator | `?outcome`, `?page`, `?page_size`, `?search` | 200 PaginatedStaffPaymentList | 401, 403 |
| `GET /api/admin/receipts/` | Search and page issued receipts | Administrator | `?page`, `?page_size`, `?search` | 200 PaginatedStaffReceiptList | 401, 403 |

## Cart

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `GET /api/orders/cart/` | Read your cart | Customer | No body | 200 Cart | 401, 403 |
| `PUT /api/orders/cart/lines/{variant_id}/` | Set an item quantity in your cart | Customer | `quantity`* | 200 Cart | 400, 401, 403, 404 |

## Checkout

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `POST /api/checkout/` | Start checkout and reserve stock | Customer | `idempotency_key`* | 200 Order, 201 Order | 400, 401, 403, 409, 503 |
| `POST /api/checkout/{order_id}/cancel/` | Cancel checkout and release stock | Customer | No body | 200 Order | 401, 403, 404, 409 |
| `POST /api/checkout/{order_id}/complete/` | Simulate the payment result | Customer | `outcome`* | 200 Order | 400, 401, 403, 404, 409, 503 |

## Orders and Receipts

| Endpoint | Operation | Access | JSON fields or parameters | Success | Errors |
| --- | --- | --- | --- | --- | --- |
| `GET /api/orders/{order_id}/` | Read your order | Customer | No body | 200 Order | 401, 403, 404 |
| `GET /api/orders/{order_id}/receipt/` | Read your order receipt | Customer | No body | 200 Receipt | 401, 403, 404 |
