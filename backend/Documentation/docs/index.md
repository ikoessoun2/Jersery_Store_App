# Rashid Jersey Store backend

The Django backend provides a public catalog, cookie-based sessions, and administrator-managed accounts. PostgreSQL stores the catalog, users, and token blacklist. Inventory provides public availability and administrator-managed stock adjustments.

| I want to… | Start here |
| --- | --- |
| Understand how a request moves through the system | [System architecture](Architecture/system.md) |
| Sign in and call the API | [API and session guide](reference/guide.md) |
| Look up an endpoint, payload, or response | [Endpoint tables](reference/endpoints.md) and [Swagger](reference/swagger.html) |
| Visualize request and checkout states | [Flow diagrams](Architecture/flows.md) |
| See what the database stores | [Model diagram and constraints](Architecture/models.md) |
| Find the right file before editing | [Code map](Architecture/code_map.md) |
| Configure deployment or inspect records | [Settings](Getting%20Started/settings.md) and [Django admin](Getting%20Started/admin.md) |
| See what remains before launch | [Production backlog](Getting%20Started/production_backlog.md) |
| Understand the catalog data and current constraints | [Catalog and inventory](Architecture/catalog.md) |
| Check availability or adjust stock | [Inventory](Architecture/inventory.md) |
| Manage a cart, simulate payment, or read a receipt | [Cart and checkout](Architecture/checkout.md) |
| Use or maintain the admin dashboard | [Administrative frontend](Architecture/frontend.md) |
| Manage accounts | [Users module](Project%20Management/application_modules/users.md) |
| Start the server or run tests | [Local setup](Getting%20Started/installation.md) and [testing](Testing/authentication_and_authorisation.md) |

Django serves this handbook at `/official-docs/`. The project uses a separate local planning file for the developer's work schedule.
