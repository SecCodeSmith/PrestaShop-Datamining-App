"""FastAPI application entrypoint.

On startup it ensures the schema exists (dev convenience — use Alembic in production),
bootstraps a first admin user, starts the APScheduler, and rehydrates report jobs.
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select

from app.api import auth, metrics, reports, settings as settings_api, users
from app.config import settings
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.user import User, UserRole
from app.reports.scheduler import get_scheduler, reload_all_schedules

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def _create_schema() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def _bootstrap_admin() -> None:
    async with SessionLocal() as db:
        count = (await db.execute(select(func.count()).select_from(User))).scalar_one()
        if count == 0:
            db.add(
                User(
                    email=settings.first_admin_email,
                    password_hash=hash_password(settings.first_admin_password),
                    role=UserRole.admin,
                )
            )
            await db.commit()
            logger.info("Created bootstrap admin user: %s", settings.first_admin_email)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await _create_schema()
    await _bootstrap_admin()
    scheduler = get_scheduler()
    scheduler.start()
    await reload_all_schedules()
    logger.info("Startup complete.")
    try:
        yield
    finally:
        scheduler.shutdown(wait=False)


app = FastAPI(title="PrestaShop Datamining API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(metrics.router)
app.include_router(reports.router)
app.include_router(settings_api.router)


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}
