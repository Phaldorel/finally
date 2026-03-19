"""Tests for the SQLite database layer."""

from __future__ import annotations

import os
import tempfile

import pytest

# Set DB_PATH before importing db modules so they pick up the test path
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["DB_PATH"] = _tmp.name

from app.db import connection  # noqa: E402
from app.db.connection import get_db, init_db, reset_initialized  # noqa: E402
from app.db import queries  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    """Ensure each test starts with a fresh database."""
    # Reset initialization flag and recreate
    reset_initialized()
    # Remove old DB file if it exists
    if os.path.exists(connection.DB_PATH):
        os.unlink(connection.DB_PATH)
    init_db()
    yield
    # Cleanup
    if os.path.exists(connection.DB_PATH):
        os.unlink(connection.DB_PATH)


class TestSchemaCreation:
    def test_tables_exist(self):
        """All expected tables should exist after init_db."""
        expected_tables = {
            "users_profile",
            "watchlist",
            "trades",
            "portfolio_snapshots",
            "chat_messages",
        }
        with get_db() as conn:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
            table_names = {row["name"] for row in rows}
        assert expected_tables.issubset(table_names)

    def test_init_db_idempotent(self):
        """Calling init_db multiple times should not raise or duplicate data."""
        reset_initialized()
        init_db()  # second call
        watchlist = queries.get_watchlist()
        tickers = [w["ticker"] for w in watchlist]
        # Should still have exactly 10 default tickers (no duplicates)
        assert len(tickers) == 10


class TestSeedData:
    def test_default_user_exists(self):
        """Default user profile should be seeded with $10,000."""
        balance = queries.get_cash_balance()
        assert balance == 10000.0

    def test_default_watchlist(self):
        """All 10 default tickers should be in the watchlist."""
        watchlist = queries.get_watchlist()
        tickers = sorted([w["ticker"] for w in watchlist])
        expected = sorted(
            ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"]
        )
        assert tickers == expected


class TestCashBalance:
    def test_update_and_retrieve(self):
        """Should update and retrieve cash balance correctly."""
        queries.update_cash_balance(5000.0)
        assert queries.get_cash_balance() == 5000.0

    def test_zero_balance(self):
        queries.update_cash_balance(0.0)
        assert queries.get_cash_balance() == 0.0


class TestWatchlistCrud:
    def test_add_ticker(self):
        entry = queries.add_to_watchlist("PYPL")
        assert entry["ticker"] == "PYPL"
        assert "id" in entry
        watchlist = queries.get_watchlist()
        tickers = [w["ticker"] for w in watchlist]
        assert "PYPL" in tickers

    def test_remove_ticker(self):
        queries.remove_from_watchlist("AAPL")
        watchlist = queries.get_watchlist()
        tickers = [w["ticker"] for w in watchlist]
        assert "AAPL" not in tickers

    def test_count_watchlist(self):
        assert queries.count_watchlist() == 10
        queries.add_to_watchlist("PYPL")
        assert queries.count_watchlist() == 11

    def test_add_duplicate_ticker_raises(self):
        """Adding a duplicate ticker should raise an IntegrityError."""
        import sqlite3

        with pytest.raises(sqlite3.IntegrityError):
            queries.add_to_watchlist("AAPL")

    def test_case_insensitive_add(self):
        """Tickers are uppercased on add."""
        entry = queries.add_to_watchlist("pypl")
        assert entry["ticker"] == "PYPL"


class TestPositionsCalculation:
    def test_buy_creates_position(self):
        queries.insert_trade("AAPL", "buy", 10, 150.0)
        positions = queries.get_positions()
        aapl = next(p for p in positions if p["ticker"] == "AAPL")
        assert aapl["quantity"] == 10
        assert aapl["avg_cost"] == 150.0

    def test_multiple_buys_avg_cost(self):
        queries.insert_trade("AAPL", "buy", 10, 100.0)
        queries.insert_trade("AAPL", "buy", 10, 200.0)
        positions = queries.get_positions()
        aapl = next(p for p in positions if p["ticker"] == "AAPL")
        assert aapl["quantity"] == 20
        assert aapl["avg_cost"] == 150.0  # (10*100 + 10*200) / 20

    def test_sell_reduces_position(self):
        queries.insert_trade("AAPL", "buy", 10, 150.0)
        queries.insert_trade("AAPL", "sell", 5, 160.0)
        positions = queries.get_positions()
        aapl = next(p for p in positions if p["ticker"] == "AAPL")
        assert aapl["quantity"] == 5
        # avg_cost is still based on buy trades only
        assert aapl["avg_cost"] == 150.0

    def test_sell_all_removes_position(self):
        queries.insert_trade("AAPL", "buy", 10, 150.0)
        queries.insert_trade("AAPL", "sell", 10, 160.0)
        positions = queries.get_positions()
        tickers = [p["ticker"] for p in positions]
        assert "AAPL" not in tickers

    def test_no_trades_empty_positions(self):
        positions = queries.get_positions()
        assert positions == []


class TestTrades:
    def test_insert_trade_returns_dict(self):
        trade = queries.insert_trade("GOOGL", "buy", 5, 175.0)
        assert trade["ticker"] == "GOOGL"
        assert trade["side"] == "buy"
        assert trade["quantity"] == 5
        assert trade["price"] == 175.0
        assert "id" in trade
        assert "executed_at" in trade


class TestPortfolioHistory:
    def test_insert_and_retrieve(self):
        queries.insert_portfolio_snapshot(10000.0)
        queries.insert_portfolio_snapshot(10500.0)
        history = queries.get_portfolio_history(limit=10)
        assert len(history) == 2
        # Oldest first
        assert history[0]["total_value"] == 10000.0
        assert history[1]["total_value"] == 10500.0

    def test_limit_respected(self):
        for i in range(10):
            queries.insert_portfolio_snapshot(10000.0 + i)
        history = queries.get_portfolio_history(limit=5)
        assert len(history) == 5
        # Should be the 5 most recent, oldest first
        assert history[0]["total_value"] == 10005.0
        assert history[4]["total_value"] == 10009.0


class TestChatMessages:
    def test_insert_user_message(self):
        msg = queries.insert_chat_message("user", "Hello")
        assert msg["role"] == "user"
        assert msg["content"] == "Hello"
        assert msg["actions"] is None

    def test_insert_assistant_message_with_actions(self):
        actions = {
            "trades_executed": [
                {"ticker": "AAPL", "side": "buy", "quantity": 10, "price": 195.5, "success": True, "error": None}
            ],
            "watchlist_changes": [],
        }
        msg = queries.insert_chat_message("assistant", "Done!", actions)
        assert msg["actions"] == actions

    def test_chat_history_ordered(self):
        queries.insert_chat_message("user", "First")
        queries.insert_chat_message("assistant", "Second")
        queries.insert_chat_message("user", "Third")
        history = queries.get_chat_history(limit=10)
        assert len(history) == 3
        assert history[0]["content"] == "First"
        assert history[2]["content"] == "Third"

    def test_chat_history_limit(self):
        for i in range(10):
            queries.insert_chat_message("user", f"Message {i}")
        history = queries.get_chat_history(limit=5)
        assert len(history) == 5
        # Most recent 5, oldest first
        assert history[0]["content"] == "Message 5"
        assert history[4]["content"] == "Message 9"
