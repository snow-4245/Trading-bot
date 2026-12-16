from dataclasses import dataclass
import pandas as pd


@dataclass(frozen=True)
class Signal:
    side: str
    entry: float
    stop: float
    target: float
    fib_level: float
    reason: str


def add_indicators(bars: pd.DataFrame) -> pd.DataFrame:
    required = {"high", "low", "close"}
    if not required.issubset(bars.columns):
        raise ValueError(f"Bars must contain {sorted(required)}")
    df = bars.copy().sort_index()
    close = df["close"].astype(float)
    high = df["high"].astype(float)
    low = df["low"].astype(float)
    df["ema20"] = close.ewm(span=20, adjust=False).mean()
    df["ema50"] = close.ewm(span=50, adjust=False).mean()
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, float("nan"))
    df["rsi14"] = 100 - (100 / (1 + rs))
    previous_close = close.shift(1)
    true_range = pd.concat([
        high - low,
        (high - previous_close).abs(),
        (low - previous_close).abs(),
    ], axis=1).max(axis=1)
    df["atr14"] = true_range.ewm(alpha=1/14, adjust=False).mean()
    return df


def latest_long_signal(bars: pd.DataFrame, lookback: int = 50,
                       zone_atr: float = 0.25) -> Signal | None:
    """Simple bullish-trend Fibonacci pullback candidate; not a prediction.

    Swing bounds use completed bars only (shifted one bar) to avoid using the
    current candle to define its own retracement levels.
    """
    if len(bars) < max(lookback + 1, 60):
        return None
    df = add_indicators(bars)
    prior = df.iloc[-lookback-1:-1]
    last = df.iloc[-1]
    swing_low = float(prior["low"].min())
    swing_high = float(prior["high"].max())
    if swing_high <= swing_low:
        return None
    close = float(last["close"])
    atr = float(last["atr14"])
    ema20, ema50, rsi = float(last["ema20"]), float(last["ema50"]), float(last["rsi14"])
    if not all(map(lambda x: pd.notna(x), [close, atr, ema20, ema50, rsi])) or atr <= 0:
        return None
    if not (close > ema50 and ema20 > ema50 and 40 <= rsi <= 68):
        return None
    fib_candidates = [(ratio, swing_high - (swing_high - swing_low) * ratio)
                      for ratio in (0.382, 0.5, 0.618)]
    ratio, level = min(fib_candidates, key=lambda item: abs(close - item[1]))
    if abs(close - level) > zone_atr * atr:
        return None
    stop = min(level - 1.5 * atr, close - 1.5 * atr)
    if stop <= 0 or stop >= close:
        return None
    target = close + 2.0 * (close - stop)
    return Signal(
        side="buy", entry=close, stop=stop, target=target, fib_level=level,
        reason=f"Bullish EMA alignment; RSI={rsi:.1f}; near {ratio:.1%} retracement",
    )
