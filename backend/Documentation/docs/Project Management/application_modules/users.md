# Users module

The custom user model authenticates by email. Email and phone number are unique. The stored roles are `CUSTOMER` and `ADMINISTRATOR`. Login requires an active account with a verified email.

| Route | Methods | Behavior |
| --- | --- | --- |
| `/api/users/me/` | GET | Return the signed-in account's profile for either role. |
| `/api/users/admin/` | GET, POST | List or create administrators. |
| `/api/users/customer/` | GET, POST | List or create customers. |
| `/api/users/admin/{id}/` | GET, PATCH | Retrieve or update an administrator. |
| `/api/users/customer/{id}/` | GET, PATCH | Retrieve or update a customer. |

The account management routes require the administrator role. The own-profile route requires a valid access cookie. Account creation accepts email, password, first name, last name, and phone number. New accounts start with an unverified email address. Request and confirm a message through the [verification flow](../../reference/guide.md#verify-an-email-address) before sign-in. Collection responses use the configured page size of 20.

PATCH accepts contact details and `is_active`. Setting `is_active` to false keeps the record and blocks access, refresh, and login while the account is inactive. Role and password changes are outside this endpoint's writable fields. Detail requests return 404 if the account is missing or belongs to the other collection. Duplicate email or phone number returns 409.


## Password recovery

The users module owns reset requests and confirmation. The project mounts these two endpoints at `/password-reset/` and `/password-reset/confirm/` so existing clients can keep using the same URLs. See the [API and session guide](../../reference/guide.md#recover-a-password) for the request flow.

- [Account management request flow](../code/users.md)
- [User management tests](../../Testing/user_creation_tests.md)
