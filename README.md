# GLD Paper-Trading Research Bot

A Python research/scanning starter for GLD using Alpaca's paper environment. **This repository does not submit orders.** The initial milestone is data validation, signal scanning, risk sizing, and tests. Automated order execution is deliberately excluded until the strategy has been reviewed and backtested.

## Current configuration

- Symbol: `GLD`
- Strategy sizing capital: `$100`
- Maximum planned risk per trade: `1%` (`$1`)
- Long-only, 15-minute bars
- Paper-only Alpaca endpoint
- Fibonacci retracement zone + EMA trend alignment + RSI filter
- ATR-derived stop estimate and 2R target estimate
- Fractional quantity sizing, capped by both risk budget and total capital

## Setup

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
```

Add your **paper** Alpaca API key and secret to `.env` locally. Never commit `.env`, paste credentials into chat, or use live keys. The bot rejects non-paper endpoints.

## Run a scan

```bash
PYTHONPATH=src python -m goldbot.main
```

The scanner validates that GLD is active/tradable, downloads recent 15-minute bars, checks for a candidate setup, and prints a risk-sized paper plan. It never submits an order.

## Tests

```bash
PYTHONPATH=src pytest -q
```

## Strategy caveats

This is a first-pass hypothesis, not a proven profitable strategy. Fibonacci levels are calculated from the prior lookback range, excluding the current bar. A candidate requires bullish EMA20/EMA50 alignment, RSI between 40 and 68, and proximity to a 38.2%, 50%, or 61.8% retracement. The stop estimate uses 1.5 ATR and the target estimate is 2R.

Before any order-routing code is considered, add historical backtests with realistic spread/slippage/fees, out-of-sample checks, walk-forward testing, drawdown and expectancy reporting, and verify GLD's account-specific tradability, fractionability, and market-data access. Paper trading is a simulation and does not guarantee live results.

## Safety

- No live-trading mode exists in this starter.
- No order submission exists in this starter.
- The `$100` strategy capital is a sizing limit; it does not reset or fund your Alpaca paper account.
- Planned stop risk is an estimate; gaps, slippage, spreads, and execution failures can cause larger losses.
