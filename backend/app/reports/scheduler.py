"""APScheduler integration: one persistent cron job per active ReportSchedule.

Jobs are stored in PostgreSQL so they survive restarts. Job callables are referenced by
import path (``app.reports.scheduler:run_report_job``) so APScheduler can rehydrate them.
"""
from __future__ import annotations

import logging

from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import create_engine

from app.config import settings
from app.db.session import SessionLocal
from app.models.report_schedule import ReportSchedule
from app.prestashop.metrics import get_sales_comparison
from app.reports.builder import build_report
from app.reports.date_rules import resolve_window
from app.reports.mailer import send_report

logger = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None


def _sync_url(url: str) -> str:
    """Map an async SQLAlchemy URL to its sync driver for the APScheduler jobstore.

    ``postgresql+psycopg`` already works synchronously; ``sqlite+aiosqlite`` (used for local
    no-Docker runs) must fall back to the plain ``sqlite`` driver.
    """
    return url.replace("sqlite+aiosqlite", "sqlite")


def get_scheduler() -> AsyncIOScheduler:
    global _scheduler
    if _scheduler is None:
        # APScheduler's jobstore is synchronous; psycopg3 drives it in sync mode too.
        jobstore_engine = create_engine(_sync_url(settings.app_database_url), pool_pre_ping=True)
        _scheduler = AsyncIOScheduler(
            jobstores={"default": SQLAlchemyJobStore(engine=jobstore_engine)},
            timezone="UTC",
        )
    return _scheduler


def _job_id(schedule_id: int) -> str:
    return f"report:{schedule_id}"


def _trigger_for(schedule: ReportSchedule) -> CronTrigger:
    if schedule.cadence == "daily":
        return CronTrigger(hour=schedule.hour, minute=0)
    if schedule.cadence == "weekly":
        return CronTrigger(day_of_week="mon", hour=schedule.hour, minute=0)
    # Default: monthly on the configured day-of-month.
    return CronTrigger(day=schedule.day_of_month, hour=schedule.hour, minute=0)


def sync_schedule(schedule: ReportSchedule) -> None:
    """Create/replace (or remove) the APScheduler job for a report schedule."""
    scheduler = get_scheduler()
    job_id = _job_id(schedule.id)
    if not schedule.is_active:
        remove_schedule(schedule.id)
        return
    scheduler.add_job(
        run_report_job,
        trigger=_trigger_for(schedule),
        id=job_id,
        args=[schedule.id],
        replace_existing=True,
        misfire_grace_time=3600,
        coalesce=True,
    )
    logger.info("Scheduled report job %s (%s)", job_id, schedule.cadence)


def remove_schedule(schedule_id: int) -> None:
    scheduler = get_scheduler()
    try:
        scheduler.remove_job(_job_id(schedule_id))
    except Exception:  # noqa: BLE001 - job may not exist
        pass


async def run_report_job(schedule_id: int) -> None:
    """Build and email the report for a single schedule. Called by APScheduler."""
    async with SessionLocal() as db:
        schedule = await db.get(ReportSchedule, schedule_id)
        if schedule is None or not schedule.is_active:
            logger.info("Skipping report job %s: missing or inactive", schedule_id)
            return

        date_from, date_to = resolve_window(schedule.date_rule)
        series = await get_sales_comparison(db, date_from, date_to, refresh=True)
        report = build_report(series, title=schedule.name)
        recipients = [r.strip() for r in schedule.recipients.split(",") if r.strip()]
        await send_report(db, recipients, report)
        logger.info("Sent report '%s' to %s", schedule.name, recipients)


async def reload_all_schedules() -> None:
    """On startup, ensure every active schedule has a live job."""
    async with SessionLocal() as db:
        from sqlalchemy import select

        rows = (
            await db.execute(select(ReportSchedule).where(ReportSchedule.is_active.is_(True)))
        ).scalars().all()
        for schedule in rows:
            sync_schedule(schedule)
