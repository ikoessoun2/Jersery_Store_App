# Local setup

From the repository root in PowerShell, create a virtual environment if needed and install the backend dependencies.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
```

Start PostgreSQL and use a local database that matches the connection settings in `backend/backend/settings/local.py`. `manage.py` defaults to `backend.settings.local`.

```powershell
cd backend
python manage.py migrate
python manage.py runserver
```

The default address is `http://127.0.0.1:8000/`. Open `/official-docs/` for the built documentation or `/api/docs/swagger/` for the API reference. The root page reads the compiled frontend from `static/dist/index.html`. The API and documentation routes work independently of that file.

See [project commands](../Project%20Management/code/scripts.md) for the documentation build and [testing](../Testing/authentication_and_authorisation.md) for database requirements when running the suite.
