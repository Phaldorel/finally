from .schemas import LLMResponse, TradeRequest, WatchlistChange


async def process_chat_mock(
    user_message: str,
    portfolio_context: str,
    conversation_history: list,
) -> LLMResponse:
    """Return deterministic mock responses for testing."""
    msg_lower = user_message.lower()

    if "buy" in msg_lower:
        return LLMResponse(
            message="I'll buy 1 share of AAPL for you.",
            trades=[TradeRequest(ticker="AAPL", side="buy", quantity=1)],
            watchlist_changes=[],
        )
    elif "sell" in msg_lower:
        return LLMResponse(
            message="I'll sell 1 share of AAPL for you.",
            trades=[TradeRequest(ticker="AAPL", side="sell", quantity=1)],
            watchlist_changes=[],
        )
    elif "watchlist" in msg_lower or "add" in msg_lower:
        return LLMResponse(
            message="I'll add PYPL to your watchlist.",
            trades=[],
            watchlist_changes=[WatchlistChange(ticker="PYPL", action="add")],
        )
    else:
        return LLMResponse(
            message=(
                "Your portfolio looks well-diversified. Current positions show a mix of "
                "tech and financial stocks. Cash balance is healthy for further opportunities."
            ),
            trades=[],
            watchlist_changes=[],
        )
