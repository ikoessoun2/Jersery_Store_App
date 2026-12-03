# Settings and deployment

| Settings module | Responsibility |
| --- | --- |
| `backend.settings.base` | Shared apps, middleware, URL configuration, authentication policy, REST defaults, Swagger groups, localization, and source assets. |
| `backend.settings.local` | Local PostgreSQL, localhost origins, debug, console mail, non-Secure cookies for HTTP development, and mock checkout. |
| `backend.settings.prod` | Environment-provided secrets, DB, hosts and mail; HTTPS, Secure cookies, deployment asset locations, and disabled mock checkout. |

## Production inputs

Set these in the deployment environment before running `backend.settings.prod`. Secret values belong in the deployment's secret store.

| Variables | Required | What they configure |
| --- | --- | --- |
| `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` | Yes | Secret signing key and comma-separated hostnames. |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` | Yes | Production database connection. |
| `POSTGRES_PORT`, `POSTGRES_SSLMODE` | No | Defaults to 5432 and required TLS. |
| `DJANGO_DEFAULT_FROM_EMAIL`, `DJANGO_EMAIL_HOST` | Yes | Outbound sender and SMTP host. |
| `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_USERNAME`, `DJANGO_EMAIL_PASSWORD` | No | SMTP port and credentials when required by the provider. The default port is 587 with TLS. |
| `DJANGO_CORS_ALLOWED_ORIGINS`, `DJANGO_CSRF_TRUSTED_ORIGINS` | No | Comma-separated frontend origins where needed. |
| `DJANGO_STATIC_URL`, `DJANGO_STATIC_ROOT`, `DJANGO_MEDIA_URL`, `DJANGO_MEDIA_ROOT` | No | Asset and media paths or URLs. |
| `DJANGO_API_COOKIE_SAMESITE` | No | Defaults to Lax for JWT and CSRF cookies. Set None only for a cross-site HTTPS frontend that needs it. |
| `DJANGO_HSTS_SECONDS` | No | HSTS duration, defaulting to one year. |

From `backend/`, run `python manage.py check --deploy --settings=backend.settings.prod` with the actual deployment inputs, then apply migrations and collect static files there. Check reverse-proxy HTTPS handling before enabling public access. Use the [production backlog](production_backlog.md) for release acceptance checks. See the [Django deployment checklist](https://docs.djangoproject.com/en/6.0/howto/deployment/checklist/).