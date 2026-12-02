# Rashid Jersey Store backend

The Django backend provides a public catalog, cookie-based sessions, and administrator-managed accounts. PostgreSQL stores the catalog, users, and token blacklist. The inventory table exists separately from the exposed API.

| I want to… | Start here |
| --- | --- |
| Understand how a request moves through the system | [System architecture](Architecture/system.md) |
| Sign in and call the API | [API and session guide](reference/guide.md) |
| Look up request fields and responses | [Swagger reference](reference/swagger.html) |
| Understand the catalog data and current constraints | [Catalog and inventory](Architecture/catalog.md) |
| Manage accounts | [Users module](Project%20Management/application_modules/users.md) |
| Start the server or run tests | [Local setup](Getting%20Started/installation.md) and [testing](Testing/authentication_and_authorisation.md) |

Django serves this handbook at `/official-docs/`. The project uses a separate local planning file for the developer's work schedule.
