# Account management request flow

The router dispatches administrator and customer management to `AdminUserViewSet` and `CustomerUserViewSet`. Both require the administrator role. Their shared queryset filters by the route's role before resolving account IDs.

`AccountCreateSerializer` validates creation input. `UserService` applies password and phone validation, and `UserRepository` creates the account through the custom manager with a hashed password and the role chosen by the route.

`AccountUpdateSerializer` accepts partial contact and activation changes. The repository writes the submitted fields in a transaction and converts duplicate email or phone number violations into conflicts. `AccountSerializer` returns the stored account data without credentials.

See the [user management tests](../../Testing/user_creation_tests.md) for account management scenarios.
