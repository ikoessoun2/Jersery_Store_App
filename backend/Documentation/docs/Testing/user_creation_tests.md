# Administrator creation tests

`apps.users.tests.AdministratorTests` exercises `POST /api/users/admin/` as an authenticated administrator.

| Test | Scenario | Expected response |
| --- | --- | --- |
| ADM-001 | Valid administrator details | 201 Created |
| ADM-002 | Invalid input | 400 Bad Request |
| ADM-003 | Missing required fields | 400 Bad Request |
| ADM-004 | Duplicate email | 409 Conflict |
| ADM-005 | Simulated administrator creation failure | 500 Internal Server Error |

These tests cover account creation. The suite has no dedicated administrator detail, update, delete, or customer account creation tests.

```powershell
python manage.py test apps.users.tests --noinput
```
