# Project commands

Run Django commands from `backend/` with the virtual environment active.

| Command | Purpose |
| --- | --- |
| `python manage.py check` | Run Django system checks. |
| `python manage.py migrate` | Apply database migrations. |
| `python manage.py test --noinput` | Run the backend suite. |
| `python manage.py runserver` | Start Django's development server. |
| `python manage.py spectacular --validate` | Generate and validate the OpenAPI schema. |
| `python manage.py spectacular --file schema.yml` | Generate raw schema output. Use a temporary file when comparing it with the reviewed contract. |

## Build the documentation

From `backend/`, run the following command, then open `/official-docs/` on the Django server.

```powershell
python -m mkdocs build --strict --config-file Documentation/mkdocs.yml
```

MkDocs reads `Documentation/docs/` and writes the site to `static/docs/`.
