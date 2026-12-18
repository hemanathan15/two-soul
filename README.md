# TWO SOULS

TWO SOULS is a Flask, SQLAlchemy and Flask-Login application for private romantic memories and administrator-managed customer pages.

## Prerequisites
- Python 3.11 or newer
- PostgreSQL 13+ (recommended; SQLite is supported for local development)
- VS Code

## Local setup
```powershell
cd C:\nothing
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `SECRET_KEY` in `.env` to a random value (for example, `python -c "import secrets; print(secrets.token_hex(32)"`). The default SQLite database is created in Flask's instance directory.

Initialize/update the schema:
```powershell
$env:FLASK_APP="app.py"
python -m flask db upgrade
```
The repository includes an initial migration. If migrations are regenerated in a fresh clone without the `migrations` directory, create them once:
```powershell
python -m flask db init
python -m flask db migrate -m "Initial schema"
python -m flask db upgrade
```

Create the first administrator interactively (no credentials are stored in source):
```powershell
python -m flask create-admin --email hemanathanarish0@gmail.com
```
The command refuses setup if an administrator already exists, prompts for the name and password securely, and hashes the password before storing it. It will not accept a password on the command line or in source control.

Open the separate administrator login at `http://127.0.0.1:5000/admin/login`. Administrator logout and password changes are available from the admin interface at `/admin/logout` and `/admin/change-password`.

Run:
```powershell
python app.py
```
Open `http://127.0.0.1:5000`.

## PostgreSQL setup
Create a database and user, then set `.env`, for example:
```text
DATABASE_URL=postgresql+psycopg://two_souls:change-me@localhost:5432/two_souls
```
The database user needs CREATE privileges for migrations. Apply migrations after changing `DATABASE_URL`.

## Test flows
1. Register a regular account and log in.
2. Open **Private Memories**, add a memory, and test date filtering.
3. Log in as the CLI-created administrator and open `/admin`.
4. Create a shared page, publish it, and generate a link.
5. Open `/p/<token>` and submit an enquiry.
6. Confirm private memories are inaccessible while logged out and that only an owner can edit/delete them.

## Security and deployment notes
- Set a strong unique `SECRET_KEY`.
- Set `FLASK_ENV=production` for secure session cookies.
- Serve behind HTTPS and set the reverse proxy to forward scheme securely.
- The PWA manifest and service worker are public-shell only; authenticated and uploaded private routes are not cached.
- Test responsive breakpoints at 360, 390, 430, 768, 1024, and 1440 pixels.
- Run `python -m flask db upgrade` after pulling Theme Studio migrations. Access `/admin/themes` as an authorized administrator.
- Keep PostgreSQL credentials in environment variables, not source control.
- Uploaded files are name-randomized and extension allowlisted; enforce server-side antivirus or object storage controls for public production use.
- CSRF protection is enabled on Flask-WTF forms.
- Run `python -m flask db upgrade` to apply On This Day fields and secure memory-share tables.
- Open `/memories/on-this-day` after login for timeline, search, filters, favourites and secure sharing.
- Theme Store is at `/theme-store` for authenticated users and `/admin/theme-store` for administrators.
- Apply `python -m flask db upgrade` to create StoreTheme and UserTheme tables.
- Animation preferences are available at `/animation-settings`. They are stored in the authenticated user's Theme Store custom settings.
- Landing and global loading components are in `app/static/css/animations.css`, `app/static/js/animations.js`, and `app/templates/base.html`.

## Render deployment
1. Push `Procfile`, `render.yaml`, `requirements.txt`, migrations and application code to GitHub.
2. In Render, create a Blueprint from the repository, or create a PostgreSQL database and Web Service manually.
3. Set `FLASK_ENV=production` and a long random `SECRET_KEY`.
4. Set `DATABASE_URL` to the Render PostgreSQL connection string.
5. Use build command `pip install -r requirements.txt && python -m flask db upgrade`.
6. Use start command `gunicorn app:app`.

Render's filesystem is ephemeral. Configure persistent storage or external object storage for production uploads.
