# Cart, checkout, and receipts

The local checkout uses simulated payments. Start and complete are enabled by local settings and return 503 when `CHECKOUT_MOCK_PAYMENTS_ENABLED` is false. The simulator accepts only an approved or declined outcome. It does not collect card data or contact a payment provider.

## Customer flow

Sign in as an active, verified customer before calling these routes. A customer can only read and complete their own orders.

| Request | Payload or result |
| --- | --- |
| `GET /api/orders/cart/` | Read the editable cart. An empty cart can have no ID yet. |
| `PUT /api/orders/cart/lines/{variant_id}/` | Send `{"quantity":2}`. Sending zero removes the item. |
| `POST /api/checkout/` | Send a UUID in `idempotency_key`. Returns a pending order and holds its stock for 15 minutes. Send the same key to retrieve that same order on retry. |
| `POST /api/checkout/{order_id}/complete/` | Send `{"outcome":"approved"}` or `{"outcome":"declined"}` in local mode. Returns the terminal order. |
| `POST /api/checkout/{order_id}/cancel/` | Cancels an unpaid order and releases its hold. |
| `GET /api/orders/{order_id}/` | Read the order's state, frozen line items, and total. |
| `GET /api/orders/{order_id}/receipt/` | Read the receipt after successful mock payment. Returns 404 before issue or for an order owned by another customer. |

A cart does not reserve inventory. Starting checkout checks every line and locks stock before creating holds. It snapshots price, SKU, and product name from the catalog. Prices and totals are represented as decimal strings. This local flow uses GBP.

## What the coordinator commits

- **Approval.** One transaction deducts the reserved units, records the simulated payment, marks the order as paid, and issues the receipt. If any write fails, all four changes roll back.
- **Decline.** The simulated payment and declined order are recorded, and the hold is released.
- **Cancellation.** The pending order becomes cancelled and its hold is released.
- **Expiry.** Availability stops counting an expired hold immediately. An attempt to complete an expired order records the expiry and returns 409.

Repeating the same terminal payment outcome returns the stored order. A conflicting outcome returns 409. The order ID correlates inventory holds and payment records. The receipt links to the order and its payment reference. Receipt delivery, real payment providers, refunds, and guest checkout are separate work.
