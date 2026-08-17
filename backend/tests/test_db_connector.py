"""Exercise the read-only shop query end-to-end against a temporary SQLite shop."""
import sqlite3
from datetime import date

import pytest

from app.config import settings
from app.prestashop import db_connector
from app.prestashop.config_provider import PrestashopConfig

_EMPTY_CFG = PrestashopConfig(
    db_host="", db_port=3306, db_name="", db_user="", db_password="",
    table_prefix="ps_", api_url="", api_key="",
)


@pytest.fixture
def sqlite_shop(tmp_path):
    db_file = tmp_path / "shop.sqlite3"
    conn = sqlite3.connect(db_file)
    conn.execute(
        "CREATE TABLE ps_orders (id INTEGER PRIMARY KEY, date_add TEXT, "
        "total_paid_real REAL, valid INTEGER)"
    )
    conn.executemany(
        "INSERT INTO ps_orders (date_add, total_paid_real, valid) VALUES (?, ?, ?)",
        [
            ("2026-08-01 10:00:00", 100.0, 1),
            ("2026-08-01 14:00:00", 50.0, 1),
            ("2026-08-01 15:00:00", 999.0, 0),   # invalid -> excluded
            ("2026-08-02 09:00:00", 200.0, 1),
            ("2026-08-04 09:00:00", 25.5, 1),
        ],
    )
    conn.commit()
    conn.close()

    prev = settings.prestashop_sqlalchemy_url
    settings.prestashop_sqlalchemy_url = f"sqlite:///{db_file.as_posix()}"
    db_connector._engine_for.cache_clear()
    yield
    settings.prestashop_sqlalchemy_url = prev
    db_connector._engine_for.cache_clear()


def test_sales_per_day_sums_valid_orders(sqlite_shop):
    result = db_connector.sales_per_day(_EMPTY_CFG, date(2026, 8, 1), date(2026, 8, 4))
    assert result["2026-08-01"] == 150.0     # 100 + 50, invalid 999 excluded
    assert result["2026-08-02"] == 200.0
    assert "2026-08-03" not in result         # no orders that day
    assert result["2026-08-04"] == 25.5


def test_guard_rejects_non_select():
    with pytest.raises(db_connector.PrestashopDBError):
        db_connector._guard_select("DELETE FROM ps_orders")
