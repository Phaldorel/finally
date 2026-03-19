"""FinAlly backend — FastAPI application entry point."""

from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Load .env from project root
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(_PROJECT_ROOT / ".env")

from app.market import PriceCache, create_market_data_source
from app.routers.chat import create_chat_router
from app.routers.health import router as health_router
from app.routers.portfolio import create_portfolio_router
from app.routers.stream import create_stream_router
from app.routers.watchlist import create_watchlist_router

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

# Shared state
price_cache = PriceCache()
market_data_source = create_market_data_source(price_cache)


async def _portfolio_snapshot_task(cache: PriceCache) -> None:
    """Background task: record portfolio value every 30 seconds."""
    while True:
        await asyncio.sleep(30)
        try:
            from app.db.queries import (
                get_cash_balance,
                get_positions,
                insert_portfolio_snapshot,
            )

            cash = get_cash_balance()
            positions = get_positions()
            positions_value = sum(
                p["quantity"] * (cache.get_price(p["ticker"]) or p["avg_cost"])
                for p in positions
            )
            total_value = cash + positions_value
            insert_portfolio_snapshot(
                snapshot_id=str(uuid4()),
                total_value=total_value,
                recorded_at=datetime.now(timezone.utc).isoformat(),
            )
            logger.debug("Portfolio snapshot: $%.2f", total_value)
        except Exception:
            logger.exception("Error recording portfolio snapshot")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    # Initialize database
    from app.db.connection import init_db

    init_db()
    logger.info("Database initialized")

    # Get watchlist tickers to start market data
    from app.db.queries import get_watchlist

    watchlist = get_watchlist()
    tickers = [w["ticker"] for w in watchlist]

    # Start market data source
    await market_data_source.start(tickers)
    logger.info("Market data source started with %d tickers", len(tickers))

    # Start portfolio snapshot background task
    snapshot_task = asyncio.create_task(_portfolio_snapshot_task(price_cache))

    yield

    # Shutdown
    snapshot_task.cancel()
    try:
        await snapshot_task
    except asyncio.CancelledError:
        pass
    await market_data_source.stop()
    logger.info("Market data source stopped")


app = FastAPI(title="FinAlly", version="0.1.0", lifespan=lifespan)

# Include API routers
app.include_router(health_router)
app.include_router(create_stream_router(price_cache))
app.include_router(create_portfolio_router(price_cache))
app.include_router(create_watchlist_router(price_cache))
app.include_router(create_chat_router(price_cache))

# Serve static frontend files if directory exists
_STATIC_DIR = Path("/app/static")
if not _STATIC_DIR.exists():
    _STATIC_DIR = _PROJECT_ROOT / "frontend" / "out"

if _STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=str(_STATIC_DIR), html=True), name="static")
    logger.info("Serving static files from %s", _STATIC_DIR)

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        """Catch-all: serve index.html for SPA client-side routing."""
        index = _STATIC_DIR / "index.html"
        if index.exists():
            return FileResponse(str(index))
        return {"detail": "Not found"}
else:
    logger.warning("No static directory found — frontend not built yet")
