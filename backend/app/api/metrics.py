"""Metrics endpoints powering the dashboard's period-comparison charts."""
from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.prestashop.metrics import get_sales_comparison
from app.schemas.metrics import ComparisonSeries

router = APIRouter(prefix="/api/metrics", tags=["metrics"])


@router.get("/sales", response_model=ComparisonSeries)
async def sales(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    granularity: str = Query(default="day"),
    refresh: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> ComparisonSeries:
    """Daily sales for the window vs the immediately preceding equal-length window.

    Defaults to the last 14 days when no window is given.
    """
    if date_to is None:
        date_to = date.today()
    if date_from is None:
        date_from = date_to - timedelta(days=13)

    try:
        return await get_sales_comparison(
            db, date_from, date_to, granularity=granularity, refresh=refresh
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except RuntimeError as exc:
        # e.g. no data source configured / shop DB unreachable
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
