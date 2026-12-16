# Trading-bot

Python momentum bot for a virtual US-stock portfolio, trading during market hours only.

## How it works
- **Signal** (`strategy.py`): rank tickers by momentum divided by volatility, and only consider names in a clean uptrend (price > fast EMA > slow EMA).
- **Risk** (`engine.py`): fixed stop, trailing stop, take-profit, trend-break exit, per-name size cap, cash reserve, cooldown after stop-outs, and a daily loss circuit-breaker that flattens and halts.
- **Execution** (`broker.py`): `PaperBroker` simulates fills with slippage. Implement the `Broker` interface to connect a real paper-trading platform.
- **Backtest** (`backtest.py`): walk-forward, so the engine only sees data up to the current bar.

All tunables are in `trading_bot/config.py`.

## Usage
```bash
pip install -r requirements.txt
python -m pytest -q
python -m trading_bot backtest --synthetic        # plumbing check only
python -m trading_bot backtest --csv closes.csv   # your own 5m closes
python -m trading_bot live --once                 # one live cycle (needs internet)
python -m trading_bot live                        # market-hours loop, state saved to state.json
```

## Caveats
- Synthetic data has built-in trends; it proves the plumbing works, not that the strategy makes money. On driftless random walks the bot loses roughly the slippage cost, as it should.
- Live data comes from yfinance (unofficial, can be delayed). Check bar timestamps before trusting it.
- Market holidays are not modelled.
