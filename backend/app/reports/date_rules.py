"""Resolve a named reporting window (e.g. "previous_month") to concrete dates."""
from __future__ import annotations

import calendar
from datetime import date, timedelta


def resolve_window(date_rule: str, today: date | None = None) -> tuple[date, date]:
    today = today or date.today()

    if date_rule == "previous_month":
        first_this = today.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        first_prev = last_prev.replace(day=1)
        return first_prev, last_prev

    if date_rule == "current_month":
        return today.replace(day=1), today

    if date_rule == "last_7_days":
        return today - timedelta(days=6), today

    if date_rule == "last_30_days":
        return today - timedelta(days=29), today

    if date_rule == "previous_full_month_to_date":
        # Same day range as this month, in the previous month.
        first_this = today.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        first_prev = last_prev.replace(day=1)
        day = min(today.day, calendar.monthrange(first_prev.year, first_prev.month)[1])
        return first_prev, first_prev.replace(day=day)

    raise ValueError(f"Unknown date_rule: {date_rule}")


AVAILABLE_RULES = [
    "previous_month",
    "current_month",
    "last_7_days",
    "last_30_days",
    "previous_full_month_to_date",
]
