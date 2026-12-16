"""Trading engine: exits first (risk), then entries (signal). Broker-agnostic."""
import math

import pandas as pd

from .broker import Broker
from .config import Config
from .strategy import score_universe, trend_broken


class Engine:
    def __init__(self, broker: Broker, cfg: Config):
        self.broker = broker
        self.cfg = cfg
        self.step_no = 0
        self.cooldown_until: dict[str, int] = {}
        self.day_start_equity: dict = {}
        self.halted_day = None

    # ---- sizing ----
    def target_weight(self) -> float:
        c = self.cfg
        return min(c.max_position_pct, c.risk_per_trade_pct / c.stop_loss_pct)

    # ---- one decision cycle ----
    def step(self, prices: pd.DataFrame, now=None) -> list[str]:
        """prices: closes up to and including the current bar. Returns action log lines."""
        self.step_no += 1
        c, b = self.cfg, self.broker
        log: list[str] = []
        last = prices.iloc[-1]
        day = (now or prices.index[-1]).date() if hasattr(now or prices.index[-1], "date") else None
        equity = b.equity(last)
        self.day_start_equity.setdefault(day, equity)

        # daily loss circuit-breaker
        if equity <= self.day_start_equity[day] * (1 - c.daily_loss_limit_pct):
            if self.halted_day != day:
                log += self._flatten(last, "daily loss limit")
                self.halted_day = day
            return log
        if self.halted_day == day:
            return log

        # exits
        for sym in list(b.positions):
            pos = b.positions[sym]
            px = float(last[sym])
            pos.high = max(pos.high, px)
            reason = None
            if px <= pos.entry * (1 - c.stop_loss_pct):
                reason = "stop"
            elif px <= pos.high * (1 - c.trailing_stop_pct) and px > pos.entry * (1 - c.stop_loss_pct):
                reason = "trailing stop"
            elif px >= pos.entry * (1 + c.take_profit_pct):
                reason = "take profit"
            elif trend_broken(prices, sym, c):
                reason = "trend broken"
            if reason:
                n = b.sell(sym, pos.qty, px)
                log.append(f"SELL {sym} x{n} @ {px:.2f} ({reason})")
                if "stop" in reason:
                    self.cooldown_until[sym] = self.step_no + c.cooldown_bars

        # entries
        slots = c.max_positions - len(b.positions)
        if slots <= 0:
            return log
        equity = b.equity(last)
        scores = score_universe(prices, c)
        for sym in scores.index:
            if slots <= 0:
                break
            if sym in b.positions or self.cooldown_until.get(sym, 0) > self.step_no:
                continue
            px = float(last[sym])
            budget = min(self.target_weight() * equity,
                         b.cash - c.cash_reserve_pct * equity)
            qty = math.floor(budget / px) if budget > 0 else 0
            if qty < 1:
                continue
            n = b.buy(sym, qty, px)
            if n:
                slots -= 1
                log.append(f"BUY  {sym} x{n} @ {px:.2f} (score {scores[sym]:.2f})")
        return log

    def _flatten(self, last, reason: str) -> list[str]:
        out = []
        for sym in list(self.broker.positions):
            n = self.broker.sell(sym, self.broker.positions[sym].qty, float(last[sym]))
            out.append(f"SELL {sym} x{n} @ {float(last[sym]):.2f} ({reason})")
        return out

    def flatten_all(self, prices: pd.DataFrame) -> list[str]:
        return self._flatten(prices.iloc[-1], "flatten")
