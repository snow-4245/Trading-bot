# GLDM Paper-Trading Research Bot

A Python research/scanning starter for GLDM using Alpaca's paper environment. **This repository does not submit orders.**

## Configuration
- Instrument: `GLDM` (SPDR Gold MiniShares Trust)
- Strategy capital: `£100`, converted to USD using the latest published ECB reference rate via Frankfurter
- Planned risk cap: `1%` of converted USD budget
- Long-only 15-minute bars; Fibonacci pullback + EMA/RSI filters; ATR stop estimate and 2R target
- Paper-only Alpaca endpoint; fractional sizing is skipped if GLDM is not fractionable on the account

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```
Add paper API credentials to `.env` locally. Never commit `.env` or paste credentials into chat.

## Run
```bash
PYTHONPATH=src python -m goldbot.main
```
The scanner converts the £100 budget, validates GLDM eligibility, fetches 15-minute bars and prints a hypothetical plan. It never submits an order.

## Tests
```bash
PYTHONPATH=src pytest -q
```

## Caveats and safety
The FX conversion uses a daily reference rate, not a live executable quote; broker conversion spreads and fees may differ. The scanner fails closed if the rate cannot be retrieved. This is an unvalidated strategy hypothesis, not evidence of profitability. Add realistic-cost backtests, out-of-sample and walk-forward validation before considering order routing. Planned stop risk is not guaranteed: gaps, slippage and execution failures can increase losses. The £100 is a strategy sizing cap, not a deposit or change to the Alpaca paper balance.
