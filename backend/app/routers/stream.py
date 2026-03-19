"""SSE streaming endpoint for live price and portfolio updates.

This module provides a unified /api/stream endpoint that pushes:
- price events: per-ticker price updates every ~500ms
- portfolio events: full portfolio state after trades
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncGenerator

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.market.cache import PriceCache

logger = logging.getLogger(__name__)

# Module-level list of queues for broadcasting portfolio events to connected clients
_portfolio_queues: list[asyncio.Queue] = []


def create_stream_router(price_cache: PriceCache) -> APIRouter:
    """Create the unified SSE streaming router."""

    router = APIRouter(prefix="/api", tags=["streaming"])

    @router.get("/stream")
    async def stream_events(request: Request) -> StreamingResponse:
        """Unified SSE endpoint for price and portfolio events.

        Event types:
          - event: price  -> {ticker, price, previous_price, timestamp, direction, ...}
          - event: portfolio -> {cash_balance, total_value, positions: [...]}
        """
        return StreamingResponse(
            _generate_events(price_cache, request),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    return router


async def broadcast_portfolio_event(data: dict) -> None:
    """Push a portfolio event to all connected SSE clients."""
    payload = json.dumps(data)
    dead_queues = []
    for q in _portfolio_queues:
        try:
            q.put_nowait(payload)
        except asyncio.QueueFull:
            dead_queues.append(q)
    for q in dead_queues:
        _portfolio_queues.remove(q)


async def _generate_events(
    price_cache: PriceCache,
    request: Request,
    interval: float = 0.5,
) -> AsyncGenerator[str, None]:
    """Async generator yielding SSE-formatted price and portfolio events."""
    yield "retry: 1000\n\n"

    # Register a queue for portfolio events
    portfolio_queue: asyncio.Queue = asyncio.Queue(maxsize=100)
    _portfolio_queues.append(portfolio_queue)

    client_ip = request.client.host if request.client else "unknown"
    logger.info("SSE client connected: %s", client_ip)

    last_version = -1

    try:
        # On connect: immediately emit all cached prices
        prices = price_cache.get_all()
        for update in prices.values():
            data = json.dumps(update.to_dict())
            yield f"event: price\ndata: {data}\n\n"
        last_version = price_cache.version

        while True:
            if await request.is_disconnected():
                logger.info("SSE client disconnected: %s", client_ip)
                break

            # Drain portfolio events
            while not portfolio_queue.empty():
                try:
                    payload = portfolio_queue.get_nowait()
                    yield f"event: portfolio\ndata: {payload}\n\n"
                except asyncio.QueueFull:
                    break

            # Emit price updates if cache has changed
            current_version = price_cache.version
            if current_version != last_version:
                last_version = current_version
                prices = price_cache.get_all()
                for update in prices.values():
                    data = json.dumps(update.to_dict())
                    yield f"event: price\ndata: {data}\n\n"

            await asyncio.sleep(interval)
    except asyncio.CancelledError:
        logger.info("SSE stream cancelled for: %s", client_ip)
    finally:
        if portfolio_queue in _portfolio_queues:
            _portfolio_queues.remove(portfolio_queue)
