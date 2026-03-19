"""Chat endpoint: LLM integration with auto-execution of trades and watchlist changes."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.market.cache import PriceCache
from app.routers.stream import broadcast_portfolio_event

logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    message: str


def create_chat_router(price_cache: PriceCache) -> APIRouter:
    """Create the chat router with access to the price cache."""
    router = APIRouter(prefix="/api", tags=["chat"])

    @router.post("/chat")
    async def chat(body: ChatRequest):
        """Send a message to the AI assistant. Returns response with any executed actions."""
        from app.db.queries import (
            add_to_watchlist,
            count_watchlist,
            get_cash_balance,
            get_chat_history,
            get_positions,
            get_watchlist,
            insert_chat_message,
            insert_portfolio_snapshot,
            insert_trade,
            remove_from_watchlist,
            update_cash_balance,
        )

        if not body.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")

        # Store user message
        insert_chat_message(
            message_id=str(uuid4()),
            role="user",
            content=body.message,
            actions=None,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

        # Build portfolio context
        cash = get_cash_balance()
        positions = get_positions()
        watchlist = get_watchlist()

        enriched_positions = []
        for pos in positions:
            ticker = pos["ticker"]
            qty = pos["quantity"]
            avg_cost = pos["avg_cost"]
            current_price = price_cache.get_price(ticker) or avg_cost
            market_value = qty * current_price
            unrealized_pnl = market_value - (qty * avg_cost)
            enriched_positions.append({
                "ticker": ticker,
                "quantity": qty,
                "avg_cost": round(avg_cost, 2),
                "current_price": round(current_price, 2),
                "market_value": round(market_value, 2),
                "unrealized_pnl": round(unrealized_pnl, 2),
            })

        positions_value = sum(p["market_value"] for p in enriched_positions)
        total_value = cash + positions_value

        portfolio_context = {
            "cash_balance": round(cash, 2),
            "total_value": round(total_value, 2),
            "positions": enriched_positions,
            "watchlist": [w["ticker"] for w in watchlist],
        }

        conversation_history = get_chat_history(limit=20)

        # Call LLM
        try:
            from app.llm.service import process_chat

            llm_response = await process_chat(
                user_message=body.message,
                portfolio_context=portfolio_context,
                conversation_history=conversation_history,
            )
        except Exception:
            logger.exception("LLM service error")
            llm_response_message = "Sorry, I couldn't process that request. Please try again."
            insert_chat_message(
                message_id=str(uuid4()),
                role="assistant",
                content=llm_response_message,
                actions=None,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            return {
                "message": llm_response_message,
                "trades_executed": [],
                "watchlist_changes": [],
            }

        # Auto-execute trades
        trades_executed = []
        for trade in llm_response.trades or []:
            ticker = trade.ticker.upper()
            side = trade.side
            quantity = trade.quantity
            current_price = price_cache.get_price(ticker)

            result = {"ticker": ticker, "side": side, "quantity": quantity, "price": None, "success": False, "error": None}

            if current_price is None:
                result["error"] = f"No price available for {ticker}"
            elif quantity <= 0:
                result["error"] = "Quantity must be positive"
            elif side == "buy":
                total_cost = quantity * current_price
                current_cash = get_cash_balance()
                if total_cost > current_cash:
                    result["error"] = f"Insufficient cash. Need ${total_cost:.2f}, have ${current_cash:.2f}"
                else:
                    update_cash_balance(current_cash - total_cost)
                    insert_trade(str(uuid4()), ticker, side, quantity, current_price, datetime.now(timezone.utc).isoformat())
                    result["price"] = current_price
                    result["success"] = True
            elif side == "sell":
                current_positions = get_positions()
                owned = 0.0
                for p in current_positions:
                    if p["ticker"] == ticker:
                        owned = p["quantity"]
                        break
                if quantity > owned:
                    result["error"] = f"Insufficient shares. Own {owned} of {ticker}"
                else:
                    total_proceeds = quantity * current_price
                    update_cash_balance(get_cash_balance() + total_proceeds)
                    insert_trade(str(uuid4()), ticker, side, quantity, current_price, datetime.now(timezone.utc).isoformat())
                    result["price"] = current_price
                    result["success"] = True

            trades_executed.append(result)

        # Auto-execute watchlist changes
        watchlist_changes = []
        for change in llm_response.watchlist_changes or []:
            ticker = change.ticker.upper()
            action = change.action
            wl_result = {"ticker": ticker, "action": action, "success": False, "error": None}

            if action == "add":
                if count_watchlist() >= 30:
                    wl_result["error"] = "Watchlist is full (maximum 30 tickers)"
                else:
                    try:
                        add_to_watchlist(ticker)
                        wl_result["success"] = True
                    except Exception as e:
                        wl_result["error"] = str(e)
            elif action == "remove":
                try:
                    remove_from_watchlist(ticker)
                    price_cache.remove(ticker)
                    wl_result["success"] = True
                except Exception as e:
                    wl_result["error"] = str(e)

            watchlist_changes.append(wl_result)

        # If any trades executed, snapshot and broadcast
        if any(t["success"] for t in trades_executed):
            new_cash = get_cash_balance()
            new_positions = get_positions()
            pos_value = sum(
                p["quantity"] * (price_cache.get_price(p["ticker"]) or p["avg_cost"])
                for p in new_positions
            )
            new_total = new_cash + pos_value
            insert_portfolio_snapshot(str(uuid4()), new_total, datetime.now(timezone.utc).isoformat())

            broadcast_positions = []
            for pos in new_positions:
                t = pos["ticker"]
                qty = pos["quantity"]
                avg_cost = pos["avg_cost"]
                cp = price_cache.get_price(t) or avg_cost
                mv = qty * cp
                cb = qty * avg_cost
                upnl = mv - cb
                pct = (upnl / cb * 100) if cb != 0 else 0.0
                broadcast_positions.append({
                    "ticker": t, "quantity": qty, "avg_cost": round(avg_cost, 2),
                    "current_price": round(cp, 2), "market_value": round(mv, 2),
                    "unrealized_pnl": round(upnl, 2), "pnl_percent": round(pct, 2),
                })
            await broadcast_portfolio_event({
                "cash_balance": round(new_cash, 2),
                "total_value": round(new_total, 2),
                "positions": broadcast_positions,
            })

        # Build actions JSON for storage
        import json
        actions = json.dumps({
            "trades_executed": trades_executed,
            "watchlist_changes": watchlist_changes,
        })

        # Store assistant message
        insert_chat_message(
            message_id=str(uuid4()),
            role="assistant",
            content=llm_response.message,
            actions=actions,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

        return {
            "message": llm_response.message,
            "trades_executed": trades_executed,
            "watchlist_changes": watchlist_changes,
        }

    return router
