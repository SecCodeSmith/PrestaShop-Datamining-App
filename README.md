# PrestaShop Datamining App

Mine data from a PrestaShop store and turn it into insights and **scheduled monthly email
reports**, with **change-over-time charts** (current period vs previous period sales).

- **Backend:** Python + FastAPI (async), PostgreSQL (app DB), Argon2id auth, APScheduler.
- **Frontend:** React + TypeScript + Vite + ECharts (single-page app).
- **Data source:** direct **read-only MySQL/MariaDB** (primary) + PrestaShop **Webservice API** (fallback).
- **Reports:** rendered as HTML + a matplotlib chart PNG, delivered over SMTP (MailHog in dev).

See [CLAUDE.md](CLAUDE.md) for the full architecture brief. Project knowledge is also stored
in the `prestashop-datamining` graf-memory workspace.

## Quick start (Docker)

```bash
cp .env.example .env
# edit .env: set JWT_SECRET, SECRETS_ENCRYPTION_KEY, and your PrestaShop DB credentials
docker compose up --build
```

Then:
- API docs:      http://localhost:8000/docs
- Frontend SPA:  http://localhost:5173
- MailHog inbox: http://localhost:8025  (captured report emails)
- Postgres:      localhost:5433

A first admin user is created on startup from `FIRST_ADMIN_EMAIL` / `FIRST_ADMIN_PASSWORD`.

## Local dev (without Docker)

```bash
# --- backend ---
cd backend
python -m venv .venv && . .venv/Scripts/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
# start postgres + mailhog only:
docker compose up -d postgres mailhog
uvicorn app.main:app --reload

# --- frontend ---
cd frontend
npm install
npm run dev
```

## Run with no Docker at all (SQLite)

For a quick local spin without Postgres/MailHog, point the app DB at SQLite and the shop at
the demo dataset:

```bash
cd backend
python -m app.scripts.seed_demo    # creates demo_shop.sqlite3
# set these (PowerShell): $env:APP_DATABASE_URL="sqlite+aiosqlite:///./app.db"
#                         $env:PRESTASHOP_SQLALCHEMY_URL="sqlite:///<abs>/demo_shop.sqlite3"
pip install aiosqlite               # async SQLite driver (dev only)
uvicorn app.main:app --reload
```

The APScheduler jobstore automatically downshifts `sqlite+aiosqlite` to the sync `sqlite`
driver. PostgreSQL remains the recommended/production database.

## Connecting to your PrestaShop store

Create a **read-only** DB user on the PrestaShop MySQL/MariaDB and put its credentials in
`.env` (or configure them in the app's Settings page). The app only issues `SELECT`
statements against the shop DB. For the fallback API, enable the PrestaShop Webservice and
generate an API key.

> The sibling Hialumed_pl dev store runs PrestaShop 9.1.4 on MariaDB (storefront `:8887`,
> phpMyAdmin `:8889`). Confirm host/port/db-name before wiring the connector.

## Seeding demo data (no PrestaShop needed)

```bash
cd backend
python -m app.scripts.seed_demo   # loads a mock ps_orders dataset into a local SQLite shop
```

## Tests

```bash
cd backend
pytest
```

## AI

Project are develop and jumpstart using the Claude Code