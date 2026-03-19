"""Unit tests for API routes using FastAPI TestClient."""

from __future__ import annotations

import sys
import time
from threading import Lock
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


class _PriceUpdate:
    """Minimal PriceUpdate for tests (avoids numpy import chain)."""

    __slots__ = ("ticker", "price", "previous_price", "timestamp")

    def __init__(self, ticker: str, price: float, previous_price: float, timestamp: float | None = None):
        self.ticker = ticker
        self.price = round(price, 2)
        self.previous_price = round(previous_price, 2)
        self.timestamp = timestamp or time.time()

    @property
    def direction(self) -> str:
        if self.price > self.previous_price:
            return "up"
        elif self.price < self.previous_price:
            return "down"
        return "flat"

    def to_dict(self) -> dict:
        return {
            "ticker": self.ticker,
            "price": self.price,
            "previous_price": self.previous_price,
            "timestamp": self.timestamp,
            "direction": self.direction,
        }


class _PriceCache:
    """Minimal PriceCache for tests (avoids numpy import chain)."""

    def __init__(self):
        self._prices: dict[str, _PriceUpdate] = {}
        self._lock = Lock()
        self._version = 0

    def update(self, ticker: str, price: float, timestamp: float | None = None) -> _PriceUpdate:
        with self._lock:
            ts = timestamp or time.time()
            prev = self._prices.get(ticker)
            previous_price = prev.price if prev else price
            update = _PriceUpdate(ticker, price, previous_price, ts)
            self._prices[ticker] = update
            self._version += 1
            return update

    def get(self, ticker: str) -> _PriceUpdate | None:
        with self._lock:
            return self._prices.get(ticker)

    def get_all(self) -> dict[str, _PriceUpdate]:
        with self._lock:
            return dict(self._prices)

    def get_price(self, ticker: str) -> float | None:
        update = self.get(ticker)
        return update.price if update else None

    def remove(self, ticker: str) -> None:
        with self._lock:
            self._prices.pop(ticker, None)

    @property
    def version(self) -> int:
        return self._version


@pytest.fixture(autouse=True)
def mock_market_and_db():
    """Mock the market and db modules to avoid numpy and real DB."""
    # Create mock modules
    mock_cache_module = MagicMock()
    mock_cache_module.PriceCache = _PriceCache

    mock_queries = MagicMock()
    mock_queries.get_cash_balance.return_value = 10000.0
    mock_queries.get_positions.return_value = []
    mock_queries.get_watchlist.return_value = [
        {"ticker": "AAPL", "added_at": "2026-03-19T00:00:00+00:00"},
        {"ticker": "GOOGL", "added_at": "2026-03-19T00:00:00+00:00"},
    ]
    mock_queries.count_watchlist.return_value = 2
    mock_queries.get_portfolio_history.return_value = []
    mock_queries.get_chat_history.return_value = []
    mock_queries.insert_trade.return_value = None
    mock_queries.update_cash_balance.return_value = None
    mock_queries.insert_portfolio_snapshot.return_value = None
    mock_queries.add_to_watchlist.return_value = None
    mock_queries.remove_from_watchlist.return_value = None
    mock_queries.insert_chat_message.return_value = None

    # Mock market package to prevent numpy import
    mock_market = MagicMock()
    mock_market.PriceCache = _PriceCache
    mock_market.cache.PriceCache = _PriceCache

    modules_to_mock = {
        "app.db.queries": mock_queries,
        "app.market": mock_market,
        "app.market.cache": mock_cache_module,
    }

    # Save existing modules and patch
    saved = {}
    for mod_name in modules_to_mock:
        if mod_name in sys.modules:
            saved[mod_name] = sys.modules[mod_name]
        sys.modules[mod_name] = modules_to_mock[mod_name]

    # Clear any cached router modules so they reimport with mocks
    for mod_name in list(sys.modules.keys()):
        if mod_name.startswith("app.routers"):
            del sys.modules[mod_name]

    yield mock_queries

    # Restore
    for mod_name in modules_to_mock:
        if mod_name in saved:
            sys.modules[mod_name] = saved[mod_name]
        else:
            sys.modules.pop(mod_name, None)

    for mod_name in list(sys.modules.keys()):
        if mod_name.startswith("app.routers"):
            del sys.modules[mod_name]


@pytest.fixture
def price_cache():
    """Create a PriceCache with some test data."""
    cache = _PriceCache()
    cache.update("AAPL", 190.50)
    cache.update("GOOGL", 175.25)
    cache.update("MSFT", 420.00)
    return cache


@pytest.fixture
def client(price_cache, mock_market_and_db):
    """Create a TestClient with mocked dependencies."""
    from fastapi import FastAPI

    from app.routers.chat import create_chat_router
    from app.routers.health import router as health_router
    from app.routers.portfolio import create_portfolio_router
    from app.routers.watchlist import create_watchlist_router

    test_app = FastAPI()
    test_app.include_router(health_router)
    test_app.include_router(create_portfolio_router(price_cache))
    test_app.include_router(create_watchlist_router(price_cache))
    test_app.include_router(create_chat_router(price_cache))

    return TestClient(test_app)


class TestHealth:
    def test_health_returns_ok(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestPortfolio:
    def test_portfolio_endpoint_shape(self, client, mock_market_and_db):
        response = client.get("/api/portfolio")
        assert response.status_code == 200
        data = response.json()
        assert "cash_balance" in data
        assert "total_value" in data
        assert "positions" in data
        assert isinstance(data["positions"], list)

    def test_portfolio_with_positions(self, client, mock_market_and_db):
        mock_market_and_db.get_positions.return_value = [
            {"ticker": "AAPL", "quantity": 10.0, "avg_cost": 180.00},
        ]
        response = client.get("/api/portfolio")
        assert response.status_code == 200
        data = response.json()
        assert len(data["positions"]) == 1
        pos = data["positions"][0]
        assert pos["ticker"] == "AAPL"
        assert pos["quantity"] == 10.0
        assert pos["current_price"] == 190.50
        assert pos["unrealized_pnl"] == 105.0

    def test_portfolio_total_value(self, client, mock_market_and_db):
        mock_market_and_db.get_cash_balance.return_value = 5000.0
        mock_market_and_db.get_positions.return_value = [
            {"ticker": "AAPL", "quantity": 10.0, "avg_cost": 180.00},
        ]
        response = client.get("/api/portfolio")
        data = response.json()
        assert data["total_value"] == 6905.0


class TestTrading:
    def test_buy_success(self, client, mock_market_and_db):
        response = client.post(
            "/api/portfolio/trade",
            json={"ticker": "AAPL", "side": "buy", "quantity": 5},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["trade"]["ticker"] == "AAPL"
        assert data["trade"]["side"] == "buy"
        assert data["trade"]["quantity"] == 5

    def test_buy_insufficient_cash(self, client, mock_market_and_db):
        mock_market_and_db.get_cash_balance.return_value = 100.0
        response = client.post(
            "/api/portfolio/trade",
            json={"ticker": "AAPL", "side": "buy", "quantity": 10},
        )
        assert response.status_code == 400
        assert "Insufficient cash" in response.json()["detail"]

    def test_sell_insufficient_shares(self, client, mock_market_and_db):
        mock_market_and_db.get_positions.return_value = [
            {"ticker": "AAPL", "quantity": 5.0, "avg_cost": 180.00},
        ]
        response = client.post(
            "/api/portfolio/trade",
            json={"ticker": "AAPL", "side": "sell", "quantity": 10},
        )
        assert response.status_code == 400
        assert "Insufficient shares" in response.json()["detail"]

    def test_sell_no_position(self, client, mock_market_and_db):
        mock_market_and_db.get_positions.return_value = []
        response = client.post(
            "/api/portfolio/trade",
            json={"ticker": "AAPL", "side": "sell", "quantity": 1},
        )
        assert response.status_code == 400
        assert "Insufficient shares" in response.json()["detail"]

    def test_zero_quantity_rejected(self, client):
        response = client.post(
            "/api/portfolio/trade",
            json={"ticker": "AAPL", "side": "buy", "quantity": 0},
        )
        assert response.status_code == 422

    def test_negative_quantity_rejected(self, client):
        response = client.post(
            "/api/portfolio/trade",
            json={"ticker": "AAPL", "side": "buy", "quantity": -5},
        )
        assert response.status_code == 422

    def test_invalid_side_rejected(self, client):
        response = client.post(
            "/api/portfolio/trade",
            json={"ticker": "AAPL", "side": "short", "quantity": 5},
        )
        assert response.status_code == 422

    def test_no_price_available(self, client, mock_market_and_db):
        response = client.post(
            "/api/portfolio/trade",
            json={"ticker": "ZZZZ", "side": "buy", "quantity": 1},
        )
        assert response.status_code == 400
        assert "No price available" in response.json()["detail"]


class TestPortfolioHistory:
    def test_history_returns_snapshots(self, client, mock_market_and_db):
        mock_market_and_db.get_portfolio_history.return_value = [
            {"total_value": 10000.0, "recorded_at": "2026-03-19T00:00:00+00:00"},
        ]
        response = client.get("/api/portfolio/history")
        assert response.status_code == 200
        data = response.json()
        assert "snapshots" in data
        assert len(data["snapshots"]) == 1

    def test_history_limit_param(self, client, mock_market_and_db):
        client.get("/api/portfolio/history?limit=100")
        mock_market_and_db.get_portfolio_history.assert_called_with(limit=100)


class TestWatchlist:
    def test_get_watchlist(self, client, mock_market_and_db):
        response = client.get("/api/watchlist")
        assert response.status_code == 200
        data = response.json()
        assert "watchlist" in data
        assert len(data["watchlist"]) == 2

    def test_add_ticker(self, client, mock_market_and_db):
        response = client.post("/api/watchlist", json={"ticker": "TSLA"})
        assert response.status_code == 200
        assert response.json()["ticker"] == "TSLA"

    def test_add_ticker_uppercase(self, client, mock_market_and_db):
        response = client.post("/api/watchlist", json={"ticker": "tsla"})
        assert response.status_code == 200
        assert response.json()["ticker"] == "TSLA"

    def test_watchlist_limit(self, client, mock_market_and_db):
        mock_market_and_db.count_watchlist.return_value = 30
        response = client.post("/api/watchlist", json={"ticker": "PYPL"})
        assert response.status_code == 400
        assert "full" in response.json()["detail"].lower()

    def test_remove_ticker(self, client, mock_market_and_db):
        response = client.delete("/api/watchlist/AAPL")
        assert response.status_code == 200
        assert response.json()["ticker"] == "AAPL"
