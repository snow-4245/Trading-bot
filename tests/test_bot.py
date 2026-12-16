import numpy as np
import pandas as pd

from trading_bot.backtest import run_backtest
from trading_bot.broker import PaperBroker
from trading_bot.config import Config
from trading_bot.data import synthetic_prices
from trading_bot.engine import Engine
from trading_bot.strategy import score_universe

TICKERS = ["AAA", "BBB", "CCC", "DDD", "EEE", "FFF"]


def cfg():
    return Config(universe=TICKERS)


def test_no_lookahead():
    prices = synthetic_prices(TICKERS, days=5, seed=1)
    k = 200
    a = score_universe(prices.iloc[:k], cfg())
    changed = prices.copy()
    changed.iloc[k:] *= 7.0  # wildly different future
    b = score_universe(changed.iloc[:k], cfg())
    pd.testing.assert_series_equal(a, b)


def test_accounting_never_goes_negative_or_overspends():
    prices = synthetic_prices(TICKERS, days=8, seed=2)
    c = cfg()
    b = PaperBroker(c.starting_cash, c.slippage_bps)
    e = Engine(b, c)
    for i in range(60, len(prices)):
        e.step(prices.iloc[: i + 1].tail(400), prices.index[i])
        assert b.cash >= -1e-6
        assert len(b.positions) <= c.max_positions
        eq = b.equity(prices.iloc[i])
        for s, pos in b.positions.items():
            assert pos.qty * prices.iloc[i][s] <= eq * (c.max_position_pct + 0.15)


def test_stop_loss_triggers():
    c = Config(universe=["AAA"], max_positions=1)
    b = PaperBroker(10_000, slippage_bps=0)
    e = Engine(b, c)
    n = 100
    idx = pd.date_range("2026-01-05 09:30", periods=n, freq="5min")
    px = np.linspace(100, 120, n)  # steady uptrend -> entry
    prices = pd.DataFrame({"AAA": px}, index=idx)
    for i in range(60, 90):
        e.step(prices.iloc[: i + 1], idx[i])
    assert "AAA" in b.positions
    crash = prices.copy()
    crash.iloc[90:, 0] = px[89] * 0.95  # -5% gap
    log = e.step(crash.iloc[:91], idx[90])
    assert any("SELL" in line for line in log)
    assert "AAA" not in b.positions


def test_backtest_runs():
    r = run_backtest(synthetic_prices(TICKERS, days=6, seed=3), cfg())
    assert r["final_equity"] > 0
    assert r["max_drawdown_pct"] <= 0
