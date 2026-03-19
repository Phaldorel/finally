"""Database query functions for all API routes."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from uuid import uuid4

from .connection import get_db


# --- User / Cash Balance ---


def get_cash_balance() -> float:
    """Return the current cash balance for the default user."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT cash_balance FROM users_profile WHERE id = 'default'"
        ).fetchone()
        return float(row["cash_balance"]) if row else 10000.0


def update_cash_balance(amount: float) -> None:
    """Set the cash balance for the default user to the given amount."""
    with get_db() as conn:
        conn.execute(
            "UPDATE users_profile SET cash_balance = ? WHERE id = 'default'",
            (amount,),
        )
        conn.commit()


# --- Watchlist ---


def get_watchlist() -> list[dict]:
    """Return all watchlist entries ordered by added_at."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, ticker, added_at FROM watchlist ORDER BY added_at"
        ).fetchall()
        return [dict(row) for row in rows]


def add_to_watchlist(ticker: str) -> dict:
    """Add a ticker to the watchlist. Returns the new entry."""
    now = datetime.now(timezone.utc).isoformat()
    entry_id = str(uuid4())
    with get_db() as conn:
        conn.execute(
            "INSERT INTO watchlist (id, ticker, added_at) VALUES (?, ?, ?)",
            (entry_id, ticker.upper(), now),
        )
        conn.commit()
    return {"id": entry_id, "ticker": ticker.upper(), "added_at": now}


def remove_from_watchlist(ticker: str) -> None:
    """Remove a ticker from the watchlist."""
    with get_db() as conn:
        conn.execute("DELETE FROM watchlist WHERE ticker = ?", (ticker.upper(),))
        conn.commit()


def count_watchlist() -> int:
    """Return the number of tickers in the watchlist."""
    with get_db() as conn:
        row = conn.execute("SELECT COUNT(*) as cnt FROM watchlist").fetchone()
        return int(row["cnt"])


# --- Trades ---


def insert_trade(ticker: str, side: str, quantity: float, price: float) -> dict:
    """Insert a trade record and return it."""
    now = datetime.now(timezone.utc).isoformat()
    trade_id = str(uuid4())
    with get_db() as conn:
        conn.execute(
            "INSERT INTO trades (id, ticker, side, quantity, price, executed_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (trade_id, ticker.upper(), side, quantity, price, now),
        )
        conn.commit()
    return {
        "id": trade_id,
        "ticker": ticker.upper(),
        "side": side,
        "quantity": quantity,
        "price": price,
        "executed_at": now,
    }


# --- Positions (derived from trades) ---


def get_positions() -> list[dict]:
    """Derive current positions from the trades table.

    Quantity = sum(buy quantities) - sum(sell quantities) per ticker.
    Average cost = weighted average of buy prices only.
    Only returns tickers with quantity > 0.
    """
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT
                ticker,
                SUM(CASE WHEN side = 'buy' THEN quantity ELSE 0 END)
                    - SUM(CASE WHEN side = 'sell' THEN quantity ELSE 0 END) AS net_qty,
                CASE
                    WHEN SUM(CASE WHEN side = 'buy' THEN quantity ELSE 0 END) > 0
                    THEN SUM(CASE WHEN side = 'buy' THEN quantity * price ELSE 0 END)
                         / SUM(CASE WHEN side = 'buy' THEN quantity ELSE 0 END)
                    ELSE 0
                END AS avg_cost
            FROM trades
            GROUP BY ticker
            HAVING net_qty > 0
            """
        ).fetchall()
        return [
            {
                "ticker": row["ticker"],
                "quantity": round(row["net_qty"], 6),
                "avg_cost": round(row["avg_cost"], 2),
            }
            for row in rows
        ]


# --- Portfolio Snapshots ---


def insert_portfolio_snapshot(total_value: float) -> dict:
    """Insert a portfolio value snapshot and return it."""
    now = datetime.now(timezone.utc).isoformat()
    snapshot_id = str(uuid4())
    with get_db() as conn:
        conn.execute(
            "INSERT INTO portfolio_snapshots (id, total_value, recorded_at) VALUES (?, ?, ?)",
            (snapshot_id, total_value, now),
        )
        conn.commit()
    return {"id": snapshot_id, "total_value": total_value, "recorded_at": now}


def get_portfolio_history(limit: int = 500) -> list[dict]:
    """Return the most recent portfolio snapshots, ordered oldest-first."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, total_value, recorded_at FROM portfolio_snapshots "
            "ORDER BY recorded_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in reversed(rows)]


# --- Chat Messages ---


def insert_chat_message(role: str, content: str, actions: dict | None = None) -> dict:
    """Insert a chat message and return it."""
    now = datetime.now(timezone.utc).isoformat()
    msg_id = str(uuid4())
    actions_json = json.dumps(actions) if actions is not None else None
    with get_db() as conn:
        conn.execute(
            "INSERT INTO chat_messages (id, role, content, actions, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (msg_id, role, content, actions_json, now),
        )
        conn.commit()
    return {
        "id": msg_id,
        "role": role,
        "content": content,
        "actions": actions,
        "created_at": now,
    }


def get_chat_history(limit: int = 50) -> list[dict]:
    """Return the most recent chat messages, ordered oldest-first."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, role, content, actions, created_at FROM chat_messages "
            "ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        results = []
        for row in reversed(rows):
            entry = dict(row)
            if entry["actions"] is not None:
                entry["actions"] = json.loads(entry["actions"])
            results.append(entry)
        return results
