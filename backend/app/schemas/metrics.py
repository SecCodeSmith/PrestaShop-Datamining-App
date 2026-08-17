from __future__ import annotations

from pydantic import BaseModel


class SeriesPoint(BaseModel):
    date: str  # ISO date (the current-period date)
    value: float


class ComparisonSeries(BaseModel):
    """Two aligned daily series: current window vs the immediately preceding window."""

    labels: list[str]            # x-axis labels (current-period dates)
    current: list[float]         # current-period values, index-aligned to labels
    previous: list[float]        # previous-period values, index-aligned by day offset
    current_total: float
    previous_total: float
    metric: str
    granularity: str
    date_from: str
    date_to: str
    prev_date_from: str
    prev_date_to: str
    source: str                  # "db", "api", or "cache"
