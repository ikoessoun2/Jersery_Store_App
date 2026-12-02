# Users module

The custom user model authenticates by email. Email and phone number are unique. The stored roles are `CUSTOMER` and `ADMINISTRATOR`. The model also stores an email verification flag, which login checks.

`GET /api/users/admin/` confirms administrator access. `POST /api/users/admin/` creates an administrator using email, password, first name, last name, and phone number. Both actions require the administrator role.

- [Administrator request flow](../code/users.md)
- [Administrator creation tests](../../Testing/user_creation_tests.md)
