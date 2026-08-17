"""Metrics orchestration: fetch sales, compute period comparison, cache the result.

Data path: direct read-only DB is tried first; on failure it falls back to the Webservice
API. Results are cached in ``MetricSnapshot`` keyed by (metric, granularity, window).
"""
from __future__ import annotations

import asyncio
import logging
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.metric_snapshot import MetricSnapshot
from app.prestashop import api_connector, db_connector
from app.prestashop.config_provider import PrestashopConfig, load_prestashop_config
from app.schemas.metrics import ComparisonSeries

logger = logging.getLogger(__name__)


def _daterange(start: date, end: date) -> list[date]:
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def _db_path_available(cfg: PrestashopConfig) -> bool:
    return bool(settings.prestashop_sqlalchemy_url) or cfg.has_db


async def _fetch_sales(
    cfg: PrestashopConfig, start: date, end: date
) -> tuple[dict[str, float], str]:
    """Return ({iso_date: value}, source) trying DB first, then the API."""
    if _db_path_available(cfg):
        try:
            data = await asyncio.to_thread(db_connector.sales_per_day, cfg, start, end)
            return data, "db"
        except Exception as exc:  # noqa: BLE001 - fall back to the API path
            logger.warning("PrestaShop DB path failed, trying API fallback: %s", exc)

    if cfg.has_api:
        data = await asyncio.to_thread(api_connector.sales_per_day, cfg, start, end)
        return data, "api"

    raise RuntimeError("No PrestaShop data source is configured (neither DB nor API).")


async def _get_cached(
    db: AsyncSession, metric: str, granularity: str, date_from: date, date_to: date
) -> MetricSnapshot | None:
    result = await db.execute(
        select(MetricSnapshot).where(
            MetricSnapshot.metric == metric,
            MetricSnapshot.granularity == granularity,
            MetricSnapshot.date_from == date_from,
            MetricSnapshot.date_to == date_to,
        )
    )
    return result.scalar_one_or_none()


async def _store_cache(
    db: AsyncSession,
    metric: str,
    granularity: str,
    date_from: date,
    date_to: date,
    payload: dict,
) -> None:
    existing = await _get_cached(db, metric, granularity, date_from, date_to)
    if existing is None:
        db.add(
            MetricSnapshot(
                metric=metric,
                granularity=granularity,
                date_from=date_from,
                date_to=date_to,
                payload=payload,
            )
        )
    else:
        existing.payload = payload
    await db.commit()


async def get_sales_comparison(
    db: AsyncSession,
    date_from: date,
    date_to: date,
    granularity: str = "day",
    refresh: bool = False,
) -> ComparisonSeries:
    """Current window vs the immediately preceding window of equal length."""
    if date_to < date_from:
        raise ValueError("date_to must be on or after date_from")

    if not refresh:
        cached = await _get_cached(db, "sales", granularity, date_from, date_to)
        if cached is not None:
            data = dict(cached.payload)
            data["source"] = "cache"
            return ComparisonSeries(**data)

    length = (date_to - date_from).days + 1
    prev_to = date_from - timedelta(days=1)
    prev_from = prev_to - timedelta(days=length - 1)

    cfg = await load_prestashop_config(db)
    # One fetch over the union window, then split into current/previous.
    raw, source = await _fetch_sales(cfg, prev_from, date_to)

    cur_days = _daterange(date_from, date_to)
    prev_days = _daterange(prev_from, prev_to)

    labels = [d.isoformat() for d in cur_days]
    current = [round(raw.get(d.isoformat(), 0.0), 2) for d in cur_days]
    previous = [round(raw.get(d.isoformat(), 0.0), 2) for d in prev_days]

    series = ComparisonSeries(
        labels=labels,
        current=current,
        previous=previous,
        current_total=round(sum(current), 2),
        previous_total=round(sum(previous), 2),
        metric="sales",
        granularity=granularity,
        date_from=date_from.isoformat(),
        date_to=date_to.isoformat(),
        prev_date_from=prev_from.isoformat(),
        prev_date_to=prev_to.isoformat(),
        source=source,
    )

    await _store_cache(
        db, "sales", granularity, date_from, date_to, series.model_dump()
    )
    return series
