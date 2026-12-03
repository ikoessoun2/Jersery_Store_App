# Inventory

Inventory stores stock on hand per catalog variant. Each variant has at most one stock row. Reading an active variant with no stock row returns zero or out of stock without creating a row. A missing variant or a variant of a soft-deleted product returns 404.

| Route | Access | Result |
| --- | --- | --- |
| `GET /api/product-variants/{variant_id}/availability/` | Public | Variant ID and `in_stock`. |
| `GET /api/inventory/{variant_id}/` | Administrator | Variant ID and exact `quantity`. |
| `POST /api/inventory/{variant_id}/adjustments/` | Administrator | Recorded adjustment and the original resulting quantity. |

## Record a movement

Send a nonzero integer `delta`, a reason, and a UUID retry key. A positive delta adds stock. A negative delta removes stock.

```json
{
  "delta": 12,
  "reason": "Supplier stock received",
  "idempotency_key": "8ac58dec-c8fb-4cbb-9ced-807e46904916"
}
```

A new adjustment returns 201. If the same administrator repeats the same variant, delta, reason, and key, the API returns the original adjustment with 200, even if later movements changed the balance. A changed request using an existing key returns 409. Submitting a movement that would put the balance outside the supported range also returns 409. Invalid payloads return 400.

## What is written

The service locks the variant before reading or creating the stock row. It writes the new balance and adjustment history in one PostgreSQL transaction. The history records the variant, administrator, reason, delta, resulting quantity, key, and timestamp. An error inserting that audit entry rolls back the balance change. The database rejects duplicate keys and prevents negative balances.

Once a variant has inventory or adjustment history, catalog deletion returns 409 because those records protect it. Public availability subtracts active checkout holds from on-hand stock. An administrator cannot adjust stock below that reserved quantity. Successful mock checkout consumes its hold and deducts stock atomically. See [Cart and checkout](checkout.md).

See the [Swagger reference](../reference/swagger.html) and [inventory acceptance tests](../Testing/inventory_acceptance.md).
