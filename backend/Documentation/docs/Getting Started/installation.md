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
python -m uvicorn backend.asgi:application --host 127.0.0.1 --port 8000 --reload
```

The default address is `http://127.0.0.1:8000/`. Open `/official-docs/` for the backend handbook, `/frontend-docs/` for the workspace handbook, or `/api/docs/swagger/` for the API reference. The root page reads the compiled frontend from `static/dist/index.html`. The API and documentation routes work independently of that file. See [real-time communication](../Architecture/communication.md) to configure Redis and start the stock alert worker.


## Create the first admin account

After migrations, open a terminal in `backend/` and run the seed command with your own email, names, and phone number.

```powershell
python manage.py seed_superuser --email admin@example.test --first-name Store --last-name Admin --phone-number "+233241234567"
```

Choose the password at the hidden prompts and sign in at `/admin/`. See [Django admin](admin.md) for seed behavior and the screens available to staff.

See [project commands](../Project%20Management/code/scripts.md) for the documentation build and [testing](../Testing/authentication_and_authorisation.md) for database requirements when running the suite.
