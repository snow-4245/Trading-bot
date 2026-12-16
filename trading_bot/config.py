"""Central configuration. Every tunable lives here so backtests and live runs share it."""
from dataclasses import dataclass, field

# Liquid, high-beta US names plus index ETFs. Edit freely.
DEFAULT_UNIVERSE = [
    "NVDA", "TSLA", "AMD", "AAPL", "MSFT", "META", "AMZN", "GOOGL",
    "AVGO", "NFLX", "PLTR", "MU", "COIN", "QQQ", "SPY",
]


@dataclass
class Config:
    # --- universe / data ---
    universe: list = field(default_factory=lambda: list(DEFAULT_UNIVERSE))
    interval: str = "5m"          # bar size used for signals
    poll_seconds: int = 300       # how often the live loop wakes up

    # --- signal parameters (in bars) ---
    fast_ema: int = 12
    slow_ema: int = 48
    mom_lookback: int = 24        # momentum window
    vol_lookback: int = 48        # volatility window for risk-adjusting momentum

    # --- portfolio / risk ---
    starting_cash: float = 100_000.0
    max_positions: int = 5
    max_position_pct: float = 0.25    # hard cap per name (fraction of equity)
    risk_per_trade_pct: float = 0.01  # equity risked per trade if the stop is hit
    cash_reserve_pct: float = 0.02    # never deploy the last 2%
    stop_loss_pct: float = 0.03       # hard stop from entry
    trailing_stop_pct: float = 0.025  # trailing stop from the high-water mark
    take_profit_pct: float = 0.08
    cooldown_bars: int = 24           # no re-entry on a name right after a stop-out
    daily_loss_limit_pct: float = 0.05  # flatten + halt for the day beyond this drawdown

    # --- execution model (used by the paper broker) ---
    slippage_bps: float = 5.0
    commission_per_share: float = 0.0

    # --- market hours (US regular session, New York time) ---
    market_tz: str = "America/New_York"
    market_open: str = "09:30"
    market_close: str = "16:00"
    # avoid the noisiest minutes right at the open and close
    skip_first_minutes: int = 5
    skip_last_minutes: int = 5
