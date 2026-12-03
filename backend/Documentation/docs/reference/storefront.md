# Storefront API handoff

[Open Swagger](/api/docs/swagger/) · [Browser authentication](../Architecture/browser_security.md)

## A shopper's first order

| Step | API | Response or behavior |
| --- | --- | --- |
| Prepare browser writes | `GET /api/csrf/` | Keep the browser cookies and send the returned token in `X-CSRFToken` on writes. Fetch a new token after login. |
| Sign up | `POST /api/users/register/` | Send `email`, `first_name`, `last_name`, `phone_number` with an international prefix, and `password`. Returns `202` for a new registration or duplicate contact details, `400` for invalid fields, and `429` if throttled. New accounts are customers and must verify before signing in. |
| Verify and sign in | `POST /api/users/email-verification/confirm/` then `POST /login/` | Send the email link's `uid` and `token` to confirm. Sign-in issues HttpOnly cookies. Request another verification message at `POST /api/users/email-verification/`. |
| Browse | `GET /api/products/?page=1`, `GET /api/product-variants/?product={id}&page=1` | Products return `images` and `primary_image`. With no uploads these are an empty array and null. The effective primary falls back to the first gallery photo. Each photo has a URL in `image`, optional `alt_text`, and its nominated primary flag. |
| Check stock | `GET /api/product-variants/{id}/availability/` | See whether the variant can be sold. Availability can still change before checkout reserves stock. |
| Build and buy | `GET /api/orders/cart/`, `PUT /api/orders/cart/lines/{variant_id}/`, `POST /api/checkout/` | The customer owns their cart. Set a quantity of zero to remove a line. The checkout start takes an idempotency key. Complete the purchase through the simulator in the test environment. |
| Find an order again | `GET /api/orders/?state=paid&page=1&page_size=20` | Returns only this customer's checkout orders, newest first, with `count`, `next`, `previous`, and `results`. Omit `state` to see all checkout orders. Each result includes the ID, state, total, currency, creation time, and hold expiry. |
| Open order details or receipt | `GET /api/orders/{order_id}/`, `GET /api/orders/{order_id}/receipt/` | Returns the customer's order lines or issued receipt. A missing or inaccessible record returns `404`. |

Set `DJANGO_CUSTOMER_EMAIL_VERIFICATION_URL` in production to the storefront's verification page URL. The email passes `uid` and `token` as query parameters, and the page submits them to the confirmation API. Configure the storefront's exact browser origin for credentialed requests. See [communication](../Architecture/communication.md) for shopper messaging and notifications.

Administrators upload images with multipart `POST /api/product-images/` using `product`, `image`, and optional `is_primary` and `alt_text`. Allowed formats are JPEG, PNG, and WebP, up to 5 MB and 4096 pixels per side. Administrators can update metadata or delete a gallery entry from the detail route. Serve the configured `MEDIA_URL` from the production media host or proxy.

Checkout remains simulated. The `apps.delivery` package reserves the application boundary for later fulfillment work.
