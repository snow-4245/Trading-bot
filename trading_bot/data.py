"""Price data sources. All return a DataFrame: index=timestamps, columns=tickers, values=close."""
import numpy as np
import pandas as pd

from .config import Config


def synthetic_prices(tickers, days=10, bars_per_day=78, seed=0) -> pd.DataFrame:
    """Geometric random walk with a shared market factor and per-name drift regimes.
    For testing the plumbing only; it says nothing about real-market profitability."""
    rng = np.random.default_rng(seed)
    n = days * bars_per_day
    market = rng.normal(0, 0.0008, n)
    cols = {}
    for t in tickers:
        drift = rng.normal(0, 0.0003) * np.sign(np.sin(np.arange(n) / rng.integers(40, 200)))
        rets = 0.6 * market + rng.normal(0, 0.0015, n) + drift
        cols[t] = 100 * rng.uniform(0.5, 4) * np.exp(np.cumsum(rets))
    days_idx = pd.bdate_range("2026-01-05", periods=days)
    idx = pd.DatetimeIndex(
        [d + pd.Timedelta(hours=9, minutes=30) + pd.Timedelta(minutes=5 * i)
         for d in days_idx for i in range(bars_per_day)]
    )
    return pd.DataFrame(cols, index=idx)


def load_csv(path) -> pd.DataFrame:
    df = pd.read_csv(path, index_col=0, parse_dates=True).sort_index()
    return df.ffill().dropna(how="all")


def fetch_yfinance(cfg: Config, period: str = "5d") -> pd.DataFrame:
    """Recent intraday bars via yfinance (unofficial, can be delayed or rate-limited)."""
    import yfinance as yf  # lazy import so tests/backtests don't need it

    raw = yf.download(cfg.universe, period=period, interval=cfg.interval,
                      auto_adjust=True, progress=False, group_by="column")
    close = raw["Close"] if "Close" in raw else raw
    return close.sort_index().ffill().dropna(how="all")
