"""Seed default data into the database."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

DEFAULT_TICKERS = ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"]


def seed_default_data(conn: sqlite3.Connection) -> None:
    """Insert default user profile and watchlist tickers if they don't already exist."""
    now = datetime.now(timezone.utc).isoformat()

    # Seed default user profile
    conn.execute(
        "INSERT OR IGNORE INTO users_profile (id, cash_balance, created_at) VALUES (?, ?, ?)",
        ("default", 10000.0, now),
    )

    # Seed default watchlist tickers
    for ticker in DEFAULT_TICKERS:
        conn.execute(
            "INSERT OR IGNORE INTO watchlist (id, ticker, added_at) VALUES (?, ?, ?)",
            (str(uuid4()), ticker, now),
        )

    conn.commit()
