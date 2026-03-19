import pytest
from unittest.mock import AsyncMock, patch

from app.llm.schemas import LLMResponse, TradeRequest, WatchlistChange
from app.llm.mock import process_chat_mock
from app.llm.service import build_context, process_chat, FALLBACK_RESPONSE
from app.llm.factory import get_chat_handler


class TestSchemas:
    def test_llm_response_with_defaults(self):
        resp = LLMResponse(message="Hello")
        assert resp.message == "Hello"
        assert resp.trades == []
        assert resp.watchlist_changes == []

    def test_llm_response_full(self):
        resp = LLMResponse(
            message="Done",
            trades=[TradeRequest(ticker="AAPL", side="buy", quantity=5)],
            watchlist_changes=[WatchlistChange(ticker="PYPL", action="add")],
        )
        assert len(resp.trades) == 1
        assert resp.trades[0].ticker == "AAPL"
        assert resp.trades[0].side == "buy"
        assert resp.trades[0].quantity == 5
        assert resp.watchlist_changes[0].action == "add"

    def test_trade_request_schema(self):
        trade = TradeRequest(ticker="TSLA", side="sell", quantity=2.5)
        assert trade.ticker == "TSLA"
        assert trade.side == "sell"
        assert trade.quantity == 2.5

    def test_watchlist_change_schema(self):
        change = WatchlistChange(ticker="META", action="remove")
        assert change.ticker == "META"
        assert change.action == "remove"


class TestMock:
    async def test_mock_buy_response(self):
        resp = await process_chat_mock("I want to buy some stock", "", [])
        assert "buy" in resp.message.lower() or "AAPL" in resp.message
        assert len(resp.trades) == 1
        assert resp.trades[0].ticker == "AAPL"
        assert resp.trades[0].side == "buy"
        assert resp.trades[0].quantity == 1

    async def test_mock_sell_response(self):
        resp = await process_chat_mock("Please sell my shares", "", [])
        assert len(resp.trades) == 1
        assert resp.trades[0].side == "sell"

    async def test_mock_watchlist_response(self):
        resp = await process_chat_mock("Add to my watchlist", "", [])
        assert len(resp.watchlist_changes) == 1
        assert resp.watchlist_changes[0].ticker == "PYPL"
        assert resp.watchlist_changes[0].action == "add"

    async def test_mock_generic_response(self):
        resp = await process_chat_mock("How is my portfolio doing?", "", [])
        assert len(resp.trades) == 0
        assert len(resp.watchlist_changes) == 0
        assert "diversified" in resp.message.lower()


class TestBuildContext:
    def test_context_with_positions(self):
        portfolio = {
            "cash_balance": 5000.0,
            "total_value": 7500.0,
            "positions": [
                {"ticker": "AAPL", "quantity": 10, "avg_cost": 190.0},
                {"ticker": "GOOGL", "quantity": 5, "avg_cost": 170.0},
            ],
        }
        watchlist = ["AAPL", "GOOGL", "MSFT"]
        prices = {"AAPL": 195.0, "GOOGL": 175.0, "MSFT": 420.0}

        ctx = build_context(portfolio, watchlist, prices)
        assert "$5,000.00" in ctx
        assert "$7,500.00" in ctx
        assert "AAPL" in ctx
        assert "GOOGL" in ctx
        assert "MSFT" in ctx

    def test_context_empty_portfolio(self):
        portfolio = {"cash_balance": 10000.0, "total_value": 10000.0, "positions": []}
        ctx = build_context(portfolio, [], {})
        assert "$10,000.00" in ctx
        assert "No open positions" in ctx

    def test_context_missing_price(self):
        portfolio = {"cash_balance": 10000.0, "positions": []}
        ctx = build_context(portfolio, ["AAPL"], {})
        assert "price unavailable" in ctx


class TestFactory:
    def test_factory_returns_mock(self, monkeypatch):
        monkeypatch.setenv("LLM_MOCK", "true")
        handler = get_chat_handler()
        assert handler is process_chat_mock

    def test_factory_returns_real(self, monkeypatch):
        monkeypatch.setenv("LLM_MOCK", "false")
        handler = get_chat_handler()
        assert handler is process_chat

    def test_factory_default_is_real(self, monkeypatch):
        monkeypatch.delenv("LLM_MOCK", raising=False)
        handler = get_chat_handler()
        assert handler is process_chat


class TestProcessChat:
    async def test_fallback_on_error(self):
        with patch("app.llm.service.litellm") as mock_litellm:
            mock_litellm.acompletion = AsyncMock(side_effect=Exception("API down"))
            resp = await process_chat("hello", "context", [])
            assert resp.message == FALLBACK_RESPONSE.message
            assert resp.trades == []
            assert resp.watchlist_changes == []
