"""Create a local SQLite "PrestaShop" shop with mock orders for demoing without a real store.

Run:  python -m app.scripts.seed_demo
Then set in your .env:  PRESTASHOP_SQLALCHEMY_URL=sqlite:///<abs path>/demo_shop.sqlite3

The table shape mirrors the columns the connector reads from ``ps_orders``:
``date_add`` (datetime), ``total_paid_real`` (amount), ``valid`` (0/1).
"""
from __future__ import annotations

import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "demo_shop.sqlite3"
DAYS = 60           # ~2 months so previous-period comparison has data
ORDERS_PER_DAY = (3, 12)


def seed() -> Path:
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE ps_orders (
            id_order        INTEGER PRIMARY KEY AUTOINCREMENT,
            date_add        TEXT NOT NULL,
            total_paid_real REAL NOT NULL,
            valid           INTEGER NOT NULL DEFAULT 1
        )
        """
    )

    rng = random.Random(42)
    today = date.today()
    rows: list[tuple[str, float, int]] = []
    for offset in range(DAYS):
        day = today - timedelta(days=offset)
        # A gentle weekly rhythm + noise so the chart looks realistic.
        base = 250 + 120 * (1 if day.weekday() < 5 else 0)
        for _ in range(rng.randint(*ORDERS_PER_DAY)):
            ts = datetime(day.year, day.month, day.day, rng.randint(8, 21), rng.randint(0, 59))
            amount = round(rng.uniform(0.4, 2.2) * base, 2)
            valid = 1 if rng.random() > 0.05 else 0  # ~5% invalid/abandoned
            rows.append((ts.strftime("%Y-%m-%d %H:%M:%S"), amount, valid))

    cur.executemany(
        "INSERT INTO ps_orders (date_add, total_paid_real, valid) VALUES (?, ?, ?)", rows
    )
    conn.commit()
    conn.close()
    return DB_PATH


if __name__ == "__main__":
    path = seed()
    url = f"sqlite:///{path.as_posix()}"
    print(f"Seeded {DAYS} days of mock orders into: {path}")
    print("Add this to your .env to point the app at the demo shop:")
    print(f"  PRESTASHOP_SQLALCHEMY_URL={url}")
