"""Watchlist endpoints: view, add, and remove tickers."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.market.cache import PriceCache


class AddTickerRequest(BaseModel):
    ticker: str


def create_watchlist_router(price_cache: PriceCache) -> APIRouter:
    """Create the watchlist router with access to the price cache."""
    router = APIRouter(prefix="/api/watchlist", tags=["watchlist"])

    @router.get("")
    async def get_watchlist():
        """Get current watchlist with latest prices."""
        from app.db.queries import get_watchlist

        tickers = get_watchlist()
        result = []
        for entry in tickers:
            ticker = entry["ticker"]
            price_update = price_cache.get(ticker)
            item = {
                "ticker": ticker,
                "added_at": entry["added_at"],
            }
            if price_update:
                item.update(price_update.to_dict())
            result.append(item)
        return {"watchlist": result}

    @router.post("")
    async def add_ticker(body: AddTickerRequest):
        """Add a ticker to the watchlist (max 30)."""
        from app.db.queries import add_to_watchlist, count_watchlist

        ticker = body.ticker.upper()
        count = count_watchlist()
        if count >= 30:
            raise HTTPException(
                status_code=400,
                detail="Watchlist is full (maximum 30 tickers)",
            )

        add_to_watchlist(ticker)
        return {"success": True, "ticker": ticker}

    @router.delete("/{ticker}")
    async def remove_ticker(ticker: str):
        """Remove a ticker from the watchlist."""
        from app.db.queries import remove_from_watchlist

        ticker = ticker.upper()
        remove_from_watchlist(ticker)
        price_cache.remove(ticker)
        return {"success": True, "ticker": ticker}

    return router
