import json
import logging
import os

import litellm

from .schemas import LLMResponse

logger = logging.getLogger(__name__)

MODEL = "openrouter/openai/gpt-oss-120b"

SYSTEM_PROMPT = (
    "You are FinAlly, an AI trading assistant. "
    "Analyze portfolio composition, risk concentration, and P&L. "
    "Suggest and execute trades when asked. "
    "Manage the watchlist proactively. "
    "Be concise and data-driven. "
    "Always respond with valid structured JSON matching the required schema."
)

FALLBACK_RESPONSE = LLMResponse(
    message="Sorry, I couldn't process that request. Please try again.",
    trades=[],
    watchlist_changes=[],
)


def build_context(portfolio: dict, watchlist: list, prices: dict) -> str:
    """Format current portfolio state as readable text for the LLM prompt."""
    lines = []

    cash = portfolio.get("cash_balance", 0)
    total_value = portfolio.get("total_value", cash)
    lines.append(f"Cash Balance: ${cash:,.2f}")
    lines.append(f"Total Portfolio Value: ${total_value:,.2f}")

    positions = portfolio.get("positions", [])
    if positions:
        lines.append("\nCurrent Positions:")
        for pos in positions:
            ticker = pos.get("ticker", "???")
            qty = pos.get("quantity", 0)
            avg_cost = pos.get("avg_cost", 0)
            current_price = prices.get(ticker, avg_cost)
            unrealized_pnl = (current_price - avg_cost) * qty
            pnl_pct = ((current_price - avg_cost) / avg_cost * 100) if avg_cost else 0
            lines.append(
                f"  {ticker}: {qty} shares @ ${avg_cost:,.2f} avg | "
                f"Current: ${current_price:,.2f} | "
                f"P&L: ${unrealized_pnl:,.2f} ({pnl_pct:+.1f}%)"
            )
    else:
        lines.append("\nNo open positions.")

    if watchlist:
        lines.append("\nWatchlist:")
        for ticker in watchlist:
            price = prices.get(ticker)
            if price is not None:
                lines.append(f"  {ticker}: ${price:,.2f}")
            else:
                lines.append(f"  {ticker}: price unavailable")

    return "\n".join(lines)


async def process_chat(
    user_message: str,
    portfolio_context: str,
    conversation_history: list[dict],
) -> LLMResponse:
    """Send a chat message to the LLM and return a structured response."""
    try:
        api_key = os.getenv("OPENROUTER_API_KEY", "")
        if api_key:
            os.environ["OPENROUTER_API_KEY"] = api_key

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        for msg in conversation_history:
            messages.append({"role": msg["role"], "content": msg["content"]})

        user_content = f"[Portfolio Context]\n{portfolio_context}\n\n[User Message]\n{user_message}"
        messages.append({"role": "user", "content": user_content})

        response = await litellm.acompletion(
            model=MODEL,
            messages=messages,
            response_format=LLMResponse,
            extra_body={"provider": {"order": ["cerebras"]}},
        )

        content = response.choices[0].message.content
        if isinstance(content, str):
            parsed = json.loads(content)
            return LLMResponse(**parsed)
        return FALLBACK_RESPONSE

    except Exception:
        logger.exception("LLM call failed")
        return FALLBACK_RESPONSE
