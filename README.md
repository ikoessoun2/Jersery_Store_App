# Rashid Jersey Store

A Django backend and a React admin portal for a football gear store. Staff can manage products, photos, stock, customer accounts, and orders, and use the support inbox and notifications. The backend exposes a separate API for a customer storefront. Local checkout uses simulated payments.

| Directory | What it contains |
| --- | --- |
| `backend/` | Django API, database migrations, tests, and documentation. |
| `frontend/` | React and TypeScript source for the admin portal. |
| `backend/static/dist/` | Generated frontend files that Django serves at the site root. A fresh GitHub download needs a frontend build if this directory has no `index.html`. |

## 1. Install the tools

Extract the GitHub ZIP and open PowerShell in the folder containing both `backend` and `frontend`. The commands below use Windows PowerShell.

| Tool | Where to get it and what to install |
| --- | --- |
| **Python 3.15** | Download the installer for your machine from [Python for Windows](https://www.python.org/downloads/windows/). Enable the option to add Python to PATH if the installer offers it. |
| **PostgreSQL** | Use the [PostgreSQL Windows installer](https://www.postgresql.org/download/windows/). Install the database server and command-line tools. Keep the default port `5432` unless it is already in use, and keep the password you set for the `postgres` administrator. |
| **Docker Desktop** | Install and open [Docker Desktop for Windows](https://docs.docker.com/desktop/setup/install/windows-install/) to run Redis. If the installer asks for WSL 2, follow the setup steps on the same page and restart Windows if prompted. If Redis is already running, you can use that service instead. |
| **Node.js 24 LTS** | Use the Windows installer from [Node.js downloads](https://nodejs.org/en/download). The installer includes npm. You need Node.js to build the admin portal from source. |

Open a new PowerShell window and check the installations.

```powershell
python --version
node --version
npm.cmd --version
docker version
```

## 2. Create the PostgreSQL database

Open **SQL Shell (psql)** from the Windows Start menu. Accept the default server and database, use the port you installed PostgreSQL on, and sign in as `postgres` with the installer password. Run these commands in the SQL Shell.

```sql
CREATE ROLE jersey_store LOGIN;
\password jersey_store
CREATE DATABASE jersey_store OWNER jersey_store;
\q
```

When `\password` prompts, choose a new local password for the application role. Django reads the following environment variables in [`backend/backend/settings/local.py`](backend/backend/settings/local.py).

| Setting | Local value |
| --- | --- |
| `POSTGRES_DB` | Defaults to `jersey_store` |
| `POSTGRES_USER` | Defaults to `jersey_store` |
| `POSTGRES_PASSWORD` | Set this to the password you just chose |
| `POSTGRES_HOST` | Defaults to `127.0.0.1` |
| `POSTGRES_PORT` | Defaults to `5432`. Set it if you chose a different port. |

In every PowerShell terminal that runs Django or its worker, set your database password before starting the process. This prompts for it without writing it into your command history.

```powershell
$env:POSTGRES_PASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host 'Local database password' -AsSecureString)).Password
```

Keep your local password out of Git. Production deployments use environment variables through [`backend.settings.prod`](backend/Documentation/docs/Getting%20Started/settings.md).

## 3. Start Redis

With Docker Desktop running, open PowerShell and run this once to create the development Redis container. The port is limited to your own machine.

```powershell
docker run --name jersey-redis -d -p 127.0.0.1:6379:6379 redis:8
docker exec jersey-redis redis-cli ping
```

The second command should return `PONG`. On later sessions, start an existing stopped container with `docker start jersey-redis`. Django and the stock notification worker will both use `redis://127.0.0.1:6379/0`. For another Redis server, replace that URL with its connection URL in both terminals below.

## 4. Install the backend and build the admin portal

From the project root, create a Python virtual environment and install the backend requirements. The commands use the virtual environment directly, so you can run them without changing PowerShell's script execution policy.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

If `backend/static/dist/index.html` is missing, build the portal now. `npm ci` installs the locked dependencies, and `npm run build` compiles the admin portal directly into Django's static directory.

```powershell
cd frontend
npm.cmd ci
npm.cmd run build
cd ..
```

## 5. Migrate, create an administrator, and run the backend

From the project root, set up the database tables and create a local administrator. Replace the example email and phone number with details for your test account. The seed command prompts privately for a password.

```powershell
cd backend
$env:DJANGO_CHANNEL_REDIS_URL = "redis://127.0.0.1:6379/0"
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py seed_superuser --email admin@example.test --first-name Store --last-name Admin --phone-number "+233241234567"
..\.venv\Scripts\python.exe -m uvicorn backend.asgi:application --host 127.0.0.1 --port 8000 --reload
```

Leave that terminal open. Start the stock alert worker in a second PowerShell terminal, beginning again in the project root.

```powershell
cd backend
$env:DJANGO_CHANNEL_REDIS_URL = "redis://127.0.0.1:6379/0"
..\.venv\Scripts\python.exe manage.py process_communication --watch
```

Open the [admin portal](http://127.0.0.1:8000/). If the new administrator needs email verification, choose **Verify email**, request a link, and copy it from the Uvicorn terminal. Local Django prints mail to its terminal. Choose **I have a link** in the portal and paste the complete link before signing in.

| Address | Purpose |
| --- | --- |
| [127.0.0.1:8000](http://127.0.0.1:8000/) | React admin portal |
| [127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/) | Django admin |
| [127.0.0.1:8000/api/docs/swagger/](http://127.0.0.1:8000/api/docs/swagger/) | Interactive API reference |
| [127.0.0.1:8000/official-docs/](http://127.0.0.1:8000/official-docs/) | Backend handbook |
| [127.0.0.1:8000/frontend-docs/](http://127.0.0.1:8000/frontend-docs/) | Admin workspace handbook |

## 6. Change the frontend and rebuild it into Django

Edit the source in `frontend/src/`. For live updates as you edit, leave Django running at port 8000, open another terminal in the project root, and run the following. Vite proxies API calls and WebSockets to Django.

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open [the Vite development site](http://127.0.0.1:5173/). If Django is on another port, set `JERSEY_BACKEND_URL` in that terminal before starting Vite.

When the change is ready, run this from `frontend/` in another terminal or after stopping Vite.

```powershell
npm.cmd run build
```

Refresh the portal at port 8000 to see the new Django-served build. Commit the changes in `frontend/` when sharing your work. The generated `backend/static/dist/` directory is ignored by Git, so each fresh checkout or deployment should run the build.

## Documentation and tests

To rebuild both handbooks, run these commands from the project root.

```powershell
.\.venv\Scripts\python.exe -m mkdocs build --strict --config-file backend/Documentation/mkdocs.yml
.\.venv\Scripts\python.exe -m mkdocs build --strict --config-file frontend/mkdocs.yml
```

Run backend tests from `backend/` with `..\.venv\Scripts\python.exe manage.py test --noinput`. Django creates a separate PostgreSQL test database, so the configured role needs permission to create databases on your local development server. For browser tests, run `npx.cmd playwright install chromium` and `npm.cmd test` from `frontend/` after installing dependencies.

[Storefront API handoff](backend/Documentation/docs/reference/storefront.md) · [Frontend development](frontend/README.md) · [Production configuration](backend/Documentation/docs/Getting%20Started/settings.md)
