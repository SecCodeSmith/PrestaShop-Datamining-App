"""Read-only access to the PrestaShop MySQL/MariaDB store.

Only ``SELECT`` statements are issued. The real enforcement should be a dedicated
read-only DB user; this module adds a defensive app-level guard on top. Queries are
synchronous (SQLAlchemy Core + pymysql) and are meant to be called from async code via
``asyncio.to_thread``.
"""
from __future__ import annotations

from datetime import date
from functools import lru_cache
from urllib.parse import quote_plus

from sqlalchemy import Engine, create_engine, text

from app.config import settings
from app.prestashop.config_provider import PrestashopConfig


class PrestashopDBError(RuntimeError):
    pass


def _build_url(cfg: PrestashopConfig) -> str:
    if settings.prestashop_sqlalchemy_url:
        # Demo/testing override (e.g. a local SQLite shop).
        return settings.prestashop_sqlalchemy_url
    if not cfg.has_db:
        raise PrestashopDBError("PrestaShop DB is not configured")
    return (
        f"mysql+pymysql://{quote_plus(cfg.db_user)}:{quote_plus(cfg.db_password)}"
        f"@{cfg.db_host}:{cfg.db_port}/{cfg.db_name}?charset=utf8mb4"
    )


@lru_cache(maxsize=4)
def _engine_for(url: str) -> Engine:
    # pool_pre_ping guards against stale MySQL connections; small pool for a read path.
    return create_engine(url, pool_pre_ping=True, pool_size=3, max_overflow=2, future=True)


def _guard_select(sql: str) -> None:
    if not sql.lstrip().lower().startswith("select"):
        raise PrestashopDBError("Only SELECT statements are permitted against the shop DB")


def _run_select(cfg: PrestashopConfig, sql: str, params: dict) -> list[dict]:
    _guard_select(sql)
    engine = _engine_for(_build_url(cfg))
    with engine.connect() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
    return [dict(r) for r in rows]


def ping(cfg: PrestashopConfig) -> None:
    """Raise if the shop DB is unreachable."""
    _run_select(cfg, "SELECT 1 AS ok", {})


def sales_per_day(cfg: PrestashopConfig, date_from: date, date_to: date) -> dict[str, float]:
    """Return {ISO date: total valid sales} for [date_from, date_to] inclusive.

    Uses ``total_paid_real`` from the orders table for valid orders. ``DATE(date_add)`` is
    applied on both sides so it works identically on MySQL/MariaDB and the SQLite demo.
    """
    table = f"{cfg.table_prefix}orders"
    sql = (
        f"SELECT DATE(date_add) AS d, "
        f"COALESCE(SUM(total_paid_real), 0) AS v "
        f"FROM {table} "
        f"WHERE valid = 1 "
        f"AND DATE(date_add) >= :dfrom AND DATE(date_add) <= :dto "
        f"GROUP BY DATE(date_add) ORDER BY d"
    )
    rows = _run_select(cfg, sql, {"dfrom": date_from.isoformat(), "dto": date_to.isoformat()})
    result: dict[str, float] = {}
    for r in rows:
        d = r["d"]
        key = d.isoformat() if isinstance(d, date) else str(d)
        result[key] = float(r["v"] or 0)
    return result
