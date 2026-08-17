from datetime import date

import pytest

from app.reports.date_rules import resolve_window


def test_previous_month_full_range():
    # Mid-March -> the whole of February.
    frm, to = resolve_window("previous_month", today=date(2026, 3, 15))
    assert frm == date(2026, 2, 1)
    assert to == date(2026, 2, 28)


def test_previous_month_handles_year_boundary():
    frm, to = resolve_window("previous_month", today=date(2026, 1, 10))
    assert frm == date(2025, 12, 1)
    assert to == date(2025, 12, 31)


def test_last_7_days_inclusive():
    frm, to = resolve_window("last_7_days", today=date(2026, 8, 17))
    assert frm == date(2026, 8, 11)
    assert to == date(2026, 8, 17)


def test_unknown_rule_raises():
    with pytest.raises(ValueError):
        resolve_window("nonsense")
