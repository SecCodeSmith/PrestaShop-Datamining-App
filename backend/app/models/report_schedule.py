from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class ReportSchedule(Base, TimestampMixin):
    """A monthly (or other cadence) report to build and email.

    `recipients` is a comma-separated list of email addresses.
    `metric` selects which dataset to report (e.g. "sales").
    `date_rule` describes the reporting window, e.g. "previous_month".
    APScheduler drives execution using day_of_month + hour.
    """

    __tablename__ = "report_schedule"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    metric: Mapped[str] = mapped_column(String(50), default="sales", nullable=False)
    date_rule: Mapped[str] = mapped_column(String(50), default="previous_month", nullable=False)
    recipients: Mapped[str] = mapped_column(Text, nullable=False)

    cadence: Mapped[str] = mapped_column(String(20), default="monthly", nullable=False)
    day_of_month: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    hour: Mapped[int] = mapped_column(Integer, default=7, nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
