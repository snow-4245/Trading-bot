# GLDM Paper-Trading Bot

A Python GLDM strategy scanner with an opt-in, Alpaca paper-only bracket-order execution path. This code cannot submit live orders.

## Configuration
- Instrument is locked to `GLDM` (SPDR Gold MiniShares Trust).
- Strategy sizing budget: `£1,000`, converted to USD using the latest published ECB reference rate via Frankfurter.
- Planned risk cap: `1%` of converted USD budget per trade.
- Long-only 15-minute bars; Fibonacci pullback + EMA/RSI filters; ATR stop estimate and 2R target.
- Paper trading only. The trading client is constructed with `paper=True` and the configured endpoint must be exactly `https://paper-api.alpaca.markets`.
- Bracket execution is restricted to whole-share quantities; fractional bracket quantities are deliberately rejected.

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```
Add paper API credentials to `.env` locally. Never commit `.env` or paste credentials into chat.

## Run safely (scan only)
Keep `BOT_EXECUTE_PAPER=false` (the default):
```bash
PYTHONPATH=src python -m goldbot.main
```
The bot prints a hypothetical plan and does not submit an order.

## Opt in to paper execution
After reviewing the code and testing with paper credentials, set this in your local `.env`:
```dotenv
BOT_PAPER_ONLY=true
BOT_EXECUTE_PAPER=true
```
Then run the same command. When a qualifying signal exists, the bot checks that the account is not blocked, the US market is open, and there is no existing GLDM position or open GLDM order. It then submits one DAY market-entry bracket order with attached take-profit limit and stop-loss stop legs. If any guard fails, it submits nothing. A deterministic client order ID helps Alpaca reject duplicate submissions for the same signal bar.

The bot does not run continuously by itself: each invocation performs one scan and at most one submission. Run it manually until you have independently validated the behaviour; do not schedule unattended execution yet.

## Tests
```bash
PYTHONPATH=src pytest -q
```

## Important limitations
- This is still an unvalidated strategy hypothesis. No profitability is established; backtest with realistic spread, slippage, fees and out-of-sample data before relying on it.
- The 1% limit is planned stop risk based on the reference entry, not a guaranteed maximum realised loss. A market entry can fill above the reference price; gaps, slippage, stop execution and broker failures can increase losses.
- The strategy budget is a sizing cap, not a deposit or a change to the Alpaca paper account balance.
- The FX rate is a daily reference rate, not an executable conversion quote.
- Check the Alpaca paper order and confirm the parent and both exit legs are accepted and active. A successful API response is not a guarantee of a fill.
