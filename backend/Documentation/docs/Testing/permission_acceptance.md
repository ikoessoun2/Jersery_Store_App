# Permission acceptance tests

These tests send requests through the mounted API with either no session or a cookie obtained from `POST /login/`. Where an operation should be denied, the tests compare stored rows before and after the request.

| Test case | Behavior checked | Latest result |
| --- | --- | --- |
| W3-01 | Guests receive 401 when writing to either account-management collection or requesting their own profile. | Passes |
| W3-02 | Customers receive 403 for list, detail, create, and PATCH on both managed account collections. | Passes |
| W3-03 | A customer-supplied identifier cannot select another profile. Administrators can retrieve the peer account through the management route. | Passes |
| W3-04 | Administrators can perform catalog writes. Guests receive 401 and customers receive 403, with no catalog changes after denial. | Fails |
| W3-05 | The profile rejects POST, PUT, PATCH, and DELETE with 405 and preserves account fields. | Passes |

Run the two classes from `backend/`.

```powershell
python manage.py test apps.users.tests.AccountPermissionTests apps.catalog.tests.CatalogWritePermissionTests --noinput
```

The catalog suite applies 15 mounted write scenarios to each caller type. Each scenario runs in a database savepoint and rolls back after the assertions, so later requests start with the same fixtures. The guest and customer tests fail because the catalog views currently allow anonymous and non-administrator access. The administrator test also exposes four existing write failures in the size and product variant routes. See [catalog limitations](../Architecture/catalog.md#current-api-limitations) for the current API behavior.
