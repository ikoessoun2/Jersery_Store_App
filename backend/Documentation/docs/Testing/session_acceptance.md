# Session and profile acceptance tests

`apps.home.tests.AccountSessionAcceptanceTests` adds HTTP tests for both account roles using real login cookies. Run it from `backend/`.

```powershell
python manage.py test apps.home.tests.AccountSessionAcceptanceTests --noinput
```

| Behavior | What the tests check | Current result |
| --- | --- | --- |
| Login for both roles | Active, verified administrators and customers receive both HttpOnly cookies. | Passes |
| Password reset request | A known and an unknown email receive the same response. Only the known address receives mail. | Passes |
| Password reset confirmation | The emailed token changes the password for both roles. Invalid, expired, and reused tokens and weak passwords are rejected. | Passes |
| Own profile | Each signed-in account receives its own identity without credentials or another account's contact data. | Passes |

The email tests read links from Django's in-memory mail outbox. The expiry test advances the token generator clock without waiting. The [session guide](../reference/guide.md) describes how to call these endpoints.
