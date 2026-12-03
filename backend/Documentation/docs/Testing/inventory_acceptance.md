# Inventory acceptance tests

All 14 inventory tests pass. They exercise the public availability route, administrator stock and adjustment routes, adjustment history, and catalog deletion protection.

| Case | Tests verify | Current result |
| --- | --- | --- |
| INV-01 | Each caller sees the same public stock flag. Missing stock reads as zero without a write. Missing and hidden variants return 404. | Passes |
| INV-02 | Administrators can read quantities and make adjustments. Guests and customers are denied without changing stock or history. | Passes |
| INV-03 | First receipt creates one row. Later receipts and removals affect only the target variant and can reach zero. | Passes |
| INV-04 | Invalid deltas return 400. Insufficient stock returns 409. Rejected requests preserve the balance and history. | Passes |
| INV-05 | Adjustments record the actor, reason, time, delta, and balance. An audit-insert failure rolls back the stock write. | Passes |
| INV-06 | A replay returns its original result. A changed payload with the same key returns 409. | Passes |
| INV-07 | Concurrent writes preserve the balance and prevent overselling. Catalog deletion preserves a variant with an inventory row. | Passes |

The suite uses actual login cookies. Concurrency tests use separate database connections in a transaction test case, so the workers can see committed changes and contend on stock. The positive availability assertion prevents a missing URL from satisfying the hidden-variant test.

Run from the backend directory.

```powershell
python manage.py test apps.inventory.tests --noinput
```
