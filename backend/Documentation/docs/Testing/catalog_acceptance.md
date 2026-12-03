# Catalog acceptance tests

The catalog suite checks requests through the mounted endpoints and inspects persisted rows for operations that write. Existing behavior tests use an administrator client for writes and an anonymous client for reads. The separate [permissions matrix](permission_acceptance.md) uses real login cookies to test the role boundary.

| Case | What the tests verify | Latest result |
| --- | --- | --- |
| W4-01 | Category PATCH preserves omitted fields. A referenced category cannot be deleted. An unused category is soft-deleted and disappears from public reads. | Passes. |
| W4-02 | Product PATCH preserves omitted fields. Soft-deleted products stay in storage and disappear from public reads. | Passes. |
| W4-03 | Unused sizes can be removed. Sizes referenced by a variant return a conflict and retain their relationship. | Passes. |
| W4-04 | Variant create, list, detail, PUT, PATCH, and delete use the catalog fields. Missing variants return 404 and inventory references protect variants. | Passes. |
| W4-05 | Invalid references return 400. Duplicate SKUs or product-size pairs return 409. Rejected writes preserve stored rows. | Passes. |
| W4-06 | Guests, customers, and administrators see the same public collections and detail responses. Variants of deleted products stay hidden. | Passes. |

Run the catalog behavior and permissions tests from `backend/`.

```powershell
python manage.py test apps.catalog.tests --noinput
```

The [catalog guide](../Architecture/catalog.md) describes the behavior available today.
