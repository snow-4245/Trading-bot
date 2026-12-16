"""Signal generation. Uses only data up to the last row (no lookahead)."""
import numpy as np
import pandas as pd

from .config import Config


def _ema_last(series: pd.Series, span: int) -> float:
    return float(series.ewm(span=span, adjust=False).mean().iloc[-1])


def score_universe(prices: pd.DataFrame, cfg: Config) -> pd.Series:
    """Rank tickers by volatility-adjusted momentum, keeping only those in a clean uptrend.

    prices: DataFrame, index=timestamps (ascending), columns=tickers, values=close.
    Returns a Series (ticker -> score), best first. Empty if there isn't enough history.
    """
    need = max(cfg.slow_ema, cfg.mom_lookback, cfg.vol_lookback) + 2
    if len(prices) < need:
        return pd.Series(dtype=float)

    last = prices.iloc[-1]
    mom = last / prices.iloc[-1 - cfg.mom_lookback] - 1.0
    vol = prices.pct_change().tail(cfg.vol_lookback).std().replace(0, np.nan)
    fast = prices.apply(_ema_last, span=cfg.fast_ema)
    slow = prices.apply(_ema_last, span=cfg.slow_ema)

    uptrend = (last > fast) & (fast > slow) & (mom > 0)
    score = (mom / vol)[uptrend].dropna()
    return score.sort_values(ascending=False)


def trend_broken(prices: pd.DataFrame, symbol: str, cfg: Config) -> bool:
    """True when a held name has lost its short-term trend (price under the fast EMA
    and the fast EMA under the slow EMA)."""
    s = prices[symbol].dropna()
    if len(s) < cfg.slow_ema + 2:
        return False
    return bool(s.iloc[-1] < _ema_last(s, cfg.fast_ema) < _ema_last(s, cfg.slow_ema))
