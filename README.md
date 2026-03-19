# FinAlly — AI Trading Workstation

A visually stunning AI-powered trading workstation with live market data, simulated portfolio trading, and an LLM assistant that can analyze positions and execute trades on your behalf.

## What It Does

- **Live price streaming** — prices flash green/red on every tick via SSE
- **Simulated portfolio** — start with $10,000 in virtual cash, buy and sell with market orders
- **AI chat assistant** — ask about your portfolio, get analysis, and have the AI execute trades through natural language
- **Visualizations** — sparklines, portfolio heatmap (treemap), and P&L chart over time
- **Watchlist management** — add/remove tickers manually or via the AI

## Quick Start

```bash
# Copy and configure environment variables
cp .env.example .env
# Edit .env — add your OPENROUTER_API_KEY (required for AI chat)

# Start (macOS/Linux)
./scripts/manage.sh start

# Start (Windows PowerShell)
.\scripts\manage.ps1 start
```

Open [http://localhost:8000](http://localhost:8000). No login required.

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `OPENROUTER_API_KEY` | Yes | OpenRouter API key for LLM chat |
| `MASSIVE_API_KEY` | No | Polygon.io key for real market data (simulator used if absent) |
| `LLM_MOCK` | No | Set `true` for deterministic mock responses (testing) |

## Architecture

Single Docker container on port 8000:

- **Frontend**: Next.js (TypeScript) — static export served by FastAPI
- **Backend**: FastAPI (Python/uv) — REST + SSE streaming
- **Database**: SQLite — lazy-initialized, volume-mounted for persistence
- **Market data**: Built-in GBM simulator (default) or Massive/Polygon.io REST polling
- **AI**: LiteLLM → OpenRouter → Cerebras (`openrouter/openai/gpt-oss-120b`)

## Managing the Container

```bash
./scripts/manage.sh start    # build image and start
./scripts/manage.sh stop     # stop container (data persists)
./scripts/manage.sh restart  # stop + start
```

## Running Tests

```bash
# Backend unit tests
cd backend && uv run pytest

# E2E tests (requires app running with LLM_MOCK=true)
LLM_MOCK=true ./scripts/manage.sh start
npx playwright test
```

## Project Structure

```
finally/
├── frontend/          # Next.js TypeScript app
├── backend/           # FastAPI uv project
├── scripts/           # manage.sh / manage.ps1
├── test/              # Playwright E2E tests
├── db/                # SQLite volume mount target
├── planning/          # Architecture docs and agent specs
└── Dockerfile
```

## Design

Dark terminal aesthetic inspired by Bloomberg — `#0d1117` backgrounds, accent yellow `#ecad0a`, blue `#209dd7`. Prices are **simulated** and will diverge from real market values immediately.
