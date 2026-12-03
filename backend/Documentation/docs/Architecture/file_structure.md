# Backend repository map

| Path under `backend/` | Contents |
| --- | --- |
| `manage.py` | Django command entry point. Defaults to local settings. |
| `backend/urls.py` | Root URL configuration, API includes, and schema routes. |
| `backend/settings/` | Shared configuration and local and production settings modules. |
| `apps/home/` | Frontend and docs entry points, login, refresh, logout, and cookie authentication. |
| `apps/catalog/` | Catalog models, serializers, services, repositories, API routes, and tests. |
| `apps/users/` | Custom user model, role permissions, administrator and customer management, password recovery, profiles, and tests. |
| `apps/backoffice/` | Administrator metrics and searchable operational registers. |
| `apps/orders/` | Customer cart, frozen order lines, and receipts. |
| `apps/payments/` | Persisted payment simulator results. |
| `apps/checkout/` | Workflow coordinator and checkout integration tests. |
| `apps/inventory/` | Stock and adjustment models, routes, transactional service, and acceptance tests. |
| `schema.yml` | Checked-in OpenAPI schema. |
| `Documentation/docs/` | Authoring source for this site. |
| `Documentation/mkdocs.yml` | Site navigation and theme configuration. |
| `static/docs/` | Generated documentation served by Django. |
| `static/dist/` | Frontend build location used by the root view. |
