# Administrator request flow

The router in `apps/users/urls.py` dispatches administrator requests to `AdminUserViewSet`. The view requires authentication and the administrator role.

For account creation, `AdministratorSerializer` validates incoming fields. `UserService` applies password and phone validation, then `UserRepository` calls the custom user manager to create the account. The serializer returns administrator data with the password omitted.

See [administrator creation tests](../../Testing/user_creation_tests.md) for the response cases asserted by the suite.
