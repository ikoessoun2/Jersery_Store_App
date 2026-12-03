# User management tests

Run the users suite from `backend/`.

```powershell
python manage.py test apps.users.tests --noinput
```

## Administrator creation

`apps.users.tests.AdministratorTests` exercises `POST /api/users/admin/` using a client authenticated as an administrator.

| Test | Scenario | Expected response |
| --- | --- | --- |
| ADM-001 | Valid administrator details | 201 Created |
| ADM-002 | Invalid input | 400 Bad Request |
| ADM-003 | Missing required fields | 400 Bad Request |
| ADM-004 | Duplicate email | 409 Conflict |
| ADM-005 | Simulated administrator creation failure | 500 Internal Server Error |

## Account management acceptance tests

`apps.users.tests.UserManagementTests` contains 14 tests that authenticate through `POST /login/` and exercise the HTTP endpoints. The tests verify HTTP responses, persisted changes, and session rejection after deactivation.

| Test case ID | Behavior verified |
| --- | --- |
| W1-02 | List and retrieve administrators, with 404 for missing IDs and customer IDs. |
| W1-03 | Persist valid administrator contact changes and reject invalid or duplicate values without partial writes. |
| W1-04 | Deactivate an administrator and reject existing access, refresh, and fresh login attempts. |
| W1-05 | Create a customer with a hashed password and reject invalid or duplicate input without creating an account. |
| W1-06 | List and retrieve customers without exposing credentials, with 404 for missing IDs and administrator IDs. |
| W1-07 | Update and deactivate customers, preserving contact details on rejected updates and denying subsequent session access. |

## Email verification

`apps.users.tests.EmailVerificationTests` verifies that Django delivers one message for a known eligible account, that the request response does not disclose an unknown address, and that the delivered token enables login once. The test reads the link from Django's test outbox and checks invalid and reused tokens.

## Superuser seeding

`apps.users.tests.SeedSuperuserTests` covers creating the initial administrator and signing in to Django admin, rerunning without changing credentials, refusing to promote an existing customer, and rejecting mismatched passwords.
