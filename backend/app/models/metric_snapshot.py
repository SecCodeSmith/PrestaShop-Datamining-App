from __future__ import annotations

from datetime import date

from sqlalchemy import JSON, Date, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class MetricSnapshot(Base, TimestampMixin):
    """Cached aggregate result for a metric over a date window.

    Avoids re-querying the PrestaShop DB on every dashboard load. `payload` holds the
    computed series (JSON), keyed by (metric, granularity, date_from, date_to).
    """

    __tablename__ = "metric_snapshot"
    __table_args__ = (
        UniqueConstraint(
            "metric", "granularity", "date_from", "date_to", name="uq_snapshot_window"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    metric: Mapped[str] = mapped_column(String(50), nullable=False)
    granularity: Mapped[str] = mapped_column(String(20), default="day", nullable=False)
    date_from: Mapped[date] = mapped_column(Date, nullable=False)
    date_to: Mapped[date] = mapped_column(Date, nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
