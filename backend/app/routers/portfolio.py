"""Portfolio endpoints: positions, trading, and history."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.market.cache import PriceCache
from app.routers.stream import broadcast_portfolio_event

logger = logging.getLogger(__name__)


class TradeRequest(BaseModel):
    ticker: str
    side: str = Field(pattern="^(buy|sell)$")
    quantity: float = Field(gt=0)


def create_portfolio_router(price_cache: PriceCache) -> APIRouter:
    """Create the portfolio router with access to the price cache."""
    router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])

    @router.get("")
    async def get_portfolio():
        """Get current portfolio: positions, cash, total value, unrealized P&L."""
        from app.db.queries import get_cash_balance, get_positions

        cash = get_cash_balance()
        positions = get_positions()

        enriched_positions = []
        positions_value = 0.0

        for pos in positions:
            ticker = pos["ticker"]
            qty = pos["quantity"]
            avg_cost = pos["avg_cost"]
            current_price = price_cache.get_price(ticker) or avg_cost
            market_value = qty * current_price
            cost_basis = qty * avg_cost
            unrealized_pnl = market_value - cost_basis
            pnl_percent = (unrealized_pnl / cost_basis * 100) if cost_basis != 0 else 0.0

            positions_value += market_value
            enriched_positions.append({
                "ticker": ticker,
                "quantity": qty,
                "avg_cost": round(avg_cost, 2),
                "current_price": round(current_price, 2),
                "market_value": round(market_value, 2),
                "unrealized_pnl": round(unrealized_pnl, 2),
                "pnl_percent": round(pnl_percent, 2),
            })

        total_value = cash + positions_value

        return {
            "cash_balance": round(cash, 2),
            "total_value": round(total_value, 2),
            "positions": enriched_positions,
        }

    @router.post("/trade")
    async def execute_trade(trade: TradeRequest):
        """Execute a market order (buy or sell)."""
        from app.db.queries import (
            get_cash_balance,
            get_positions,
            insert_portfolio_snapshot,
            insert_trade,
            update_cash_balance,
        )

        ticker = trade.ticker.upper()
        side = trade.side
        quantity = trade.quantity

        current_price = price_cache.get_price(ticker)
        if current_price is None:
            raise HTTPException(status_code=400, detail=f"No price available for {ticker}")

        total_cost = quantity * current_price

        if side == "buy":
            cash = get_cash_balance()
            if total_cost > cash:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient cash. Need ${total_cost:.2f}, have ${cash:.2f}",
                )
            update_cash_balance(cash - total_cost)
        else:  # sell
            positions = get_positions()
            owned = 0.0
            for pos in positions:
                if pos["ticker"] == ticker:
                    owned = pos["quantity"]
                    break
            if quantity > owned:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient shares. Own {owned} shares of {ticker}",
                )
            update_cash_balance(get_cash_balance() + total_cost)

        # Record the trade
        insert_trade(
            trade_id=str(uuid4()),
            ticker=ticker,
            side=side,
            quantity=quantity,
            price=current_price,
            executed_at=datetime.now(timezone.utc).isoformat(),
        )

        # Snapshot portfolio value
        new_cash = get_cash_balance()
        positions = get_positions()
        positions_value = sum(
            p["quantity"] * (price_cache.get_price(p["ticker"]) or p["avg_cost"])
            for p in positions
        )
        total_value = new_cash + positions_value
        insert_portfolio_snapshot(
            snapshot_id=str(uuid4()),
            total_value=total_value,
            recorded_at=datetime.now(timezone.utc).isoformat(),
        )

        # Broadcast portfolio update via SSE
        enriched_positions = []
        for pos in positions:
            t = pos["ticker"]
            qty = pos["quantity"]
            avg_cost = pos["avg_cost"]
            cp = price_cache.get_price(t) or avg_cost
            mv = qty * cp
            cb = qty * avg_cost
            upnl = mv - cb
            pct = (upnl / cb * 100) if cb != 0 else 0.0
            enriched_positions.append({
                "ticker": t,
                "quantity": qty,
                "avg_cost": round(avg_cost, 2),
                "current_price": round(cp, 2),
                "market_value": round(mv, 2),
                "unrealized_pnl": round(upnl, 2),
                "pnl_percent": round(pct, 2),
            })

        portfolio_data = {
            "cash_balance": round(new_cash, 2),
            "total_value": round(total_value, 2),
            "positions": enriched_positions,
        }
        await broadcast_portfolio_event(portfolio_data)

        return {
            "success": True,
            "trade": {
                "ticker": ticker,
                "side": side,
                "quantity": quantity,
                "price": current_price,
            },
            "portfolio": portfolio_data,
        }

    @router.get("/history")
    async def get_portfolio_history(limit: int = 500):
        """Get portfolio value snapshots for the P&L chart."""
        from app.db.queries import get_portfolio_history

        snapshots = get_portfolio_history(limit=limit)
        return {"snapshots": snapshots}

    return router
