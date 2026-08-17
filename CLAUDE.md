# CLAUDE.md — PrestaShop Datamining App

> Project context for Claude Code. This file and the **graf-memory** knowledge graph
> (workspace: `prestashop-datamining`) are kept as **two coexisting context stores** —
> update both when project facts change. CLAUDE.md is the human-readable brief; graf-memory
> holds the same knowledge as a queryable graph (`recall`, `expand`, `read_graph`).

## What this is
A web app that **mines data from a PrestaShop store** and turns it into insights and
scheduled email reports. Core capabilities:
- Own **user database** with strong password hashing.
- Connects to an **SMTP server** to deliver reports.
- **Monthly** report scheduling.
- **Change-over-time charts** — e.g. sales for the current period vs the previous period
  ("Sprzedaż" vs "Sprzedaż (poprzedni okres)").

## Tech stack (decisions locked)
| Layer | Choice |
|-------|--------|
| Backend | Python + **FastAPI** (async), Uvicorn |
| App DB | **PostgreSQL** (via SQLAlchemy 2.0 async + psycopg 3, Alembic migrations) |
| PrestaShop source | **Both**: direct read-only **MySQL/MariaDB** (pymysql) *primary* + **Webservice API** (httpx) *fallback* |
| Auth | **Argon2id** (`argon2-cffi`) password hashing + **JWT** (`PyJWT`) |
| Secrets at rest | **Fernet** (`cryptography`) — encrypt SMTP password, PS DB creds, API key |
| Reporting | **aiosmtplib** send + **matplotlib** for the chart PNG embedded in the email |
| Scheduling | **APScheduler** (Postgres jobstore, monthly cron) |
| Frontend | **React + TypeScript + Vite**, **ECharts** (`echarts-for-react`), React Router, TanStack Query, axios |
| Dev infra | docker-compose: postgres + backend + frontend + **MailHog** (local SMTP catcher) |

Do **not** use `prestapyt` (unmaintained, XML-only), `python-jose`, or `passlib` — use the
libraries in the table above instead.

## Target PrestaShop store (data source)
Context inherited from the sibling **Hialumed_pl** theme project (graf workspace
`prestaTheme`). **Confirm these before wiring the connector**, but as of last known state:
- **PrestaShop 9** image (`prestashop/prestashop:9`, resolves to **9.1.4**), **MariaDB** backend.
- Dev store: `http://localhost:8887`, admin folder `admin-dev`, **phpMyAdmin** `localhost:8889`.
- Runs via `docker/docker-compose-prestashop.yml` in the theme repo (separate project).
- Store is Polish (pl) — labels/reports may need PL localization.
- The mining app should use a **dedicated read-only DB user** and never write to the shop DB.

### Key PrestaShop tables for mining (PS9, prefix usually `ps_`)
- `ps_orders` — one row per order; `total_paid_real`, `date_add`, `valid`, `id_currency`.
- `ps_order_detail` — line items (product, qty, unit price).
- `ps_product` / `ps_product_lang` — catalog.
- `ps_customer` — customers.
- Sales-per-day = `SUM(total_paid_real)` grouped by `DATE(date_add)` where `valid = 1`.
- "Previous period" = same window shifted back by its own length; align the two series by
  day offset so the chart overlays them.

## Security conventions
- Passwords: `argon2.PasswordHasher` (Argon2id), OWASP-grade params (memory-hard). The user's
  "strong hash, min 20" requirement = high work factor; Argon2 exceeds a literal 20 rounds.
  Rehash on parameter upgrade during verify.
- All stored third-party secrets encrypted at rest with Fernet (key from env, never committed).
- Read-only MySQL/MariaDB user for PrestaShop; connector restricted to SELECT.
- Short-lived JWT access tokens; passwords never logged; CORS locked to the SPA origin.

## Planned layout
```
backend/   FastAPI app (app/main.py, config.py, db/, models/, schemas/, core/{security,crypto,deps},
           api/{auth,users,metrics,reports,settings}, prestashop/{db_connector,api_connector,metrics},
           reports/{builder,mailer,scheduler}, alembic/, tests/)
frontend/  React+Vite SPA (src/{api,auth,pages/{Dashboard,Reports,Settings},components/PeriodComparisonChart})
docker-compose.yml  (postgres, backend, frontend, mailhog)
```

## Status
Scaffolded and verified (2026-08-17). Backend: `pytest` green (11 tests), full HTTP e2e
passed over SQLite (login → metrics period-comparison → schedule persisted → graceful SMTP
failure), matplotlib report chart renders. Frontend: `npm run build` + `tsc` clean.

## Dev workflow
- `docker compose up --build` → postgres + mailhog + backend + frontend. Schema is created
  on startup (dev); a first admin is bootstrapped from `FIRST_ADMIN_*`.
- No-Docker path: app DB `sqlite+aiosqlite:///./app.db` + `PRESTASHOP_SQLALCHEMY_URL` at the
  demo shop (`python -m app.scripts.seed_demo`). The APScheduler jobstore auto-downshifts
  `sqlite+aiosqlite` → sync `sqlite` (`app/reports/scheduler.py:_sync_url`).
- Point SMTP config at **MailHog** in dev to inspect report emails.
- Verify: `/api/metrics/sales?...&compare=previous_period` returns two aligned series; the
  dashboard chart matches the reference screenshot; test "send now" and a near-term job.

## Key files
- Security: `app/core/security.py` (Argon2id, `time_cost` default 20), `app/core/crypto.py` (Fernet).
- Mining: `app/prestashop/{db_connector,api_connector,metrics}.py` (DB primary → API fallback).
- Reports: `app/reports/{builder,mailer,scheduler,date_rules}.py`.
- Frontend chart: `frontend/src/components/PeriodComparisonChart.tsx`.

## Conventions
- Match existing code style when editing; keep secrets out of git; async-first backend.
- When project facts change, update **both** this file and the `prestashop-datamining`
  graf-memory workspace.
```
