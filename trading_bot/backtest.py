"""Walk-forward backtest: at each bar the engine sees only data up to that bar."""
import numpy as np
import pandas as pd

from .broker import PaperBroker
from .config import Config
from .engine import Engine


def run_backtest(prices: pd.DataFrame, cfg: Config | None = None) -> dict:
    cfg = cfg or Config()
    prices = prices[[t for t in cfg.universe if t in prices.columns]]
    broker = PaperBroker(cfg.starting_cash, cfg.slippage_bps, cfg.commission_per_share)
    engine = Engine(broker, cfg)

    warmup = max(cfg.slow_ema, cfg.mom_lookback, cfg.vol_lookback) + 2
    curve, times, log = [], [], []
    for i in range(warmup, len(prices)):
        window = prices.iloc[: i + 1].tail(400)  # tail keeps each step cheap
        log += engine.step(window, prices.index[i])
        curve.append(broker.equity(prices.iloc[i]))
        times.append(prices.index[i])

    equity = pd.Series(curve, index=times)
    sells = [t for t in broker.trades if t["side"] == "sell"]
    wins = [t for t in sells if t["pnl"] > 0]
    peak = equity.cummax()
    return {
        "final_equity": float(equity.iloc[-1]) if len(equity) else cfg.starting_cash,
        "return_pct": float((equity.iloc[-1] / cfg.starting_cash - 1) * 100) if len(equity) else 0.0,
        "max_drawdown_pct": float(((equity / peak) - 1).min() * 100) if len(equity) else 0.0,
        "trades": len(broker.trades),
        "closed_trades": len(sells),
        "win_rate_pct": float(len(wins) / len(sells) * 100) if sells else 0.0,
        "equity_curve": equity,
        "log": log,
    }
