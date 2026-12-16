"""Live loop: wakes up during market hours, pulls fresh bars, runs one engine step."""
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from .broker import PaperBroker
from .config import Config
from .data import fetch_yfinance
from .engine import Engine

STATE_FILE = Path("state.json")


def in_trading_window(now_utc: datetime, cfg: Config) -> bool:
    ny = now_utc.astimezone(ZoneInfo(cfg.market_tz))
    if ny.weekday() >= 5:
        return False
    oh, om = map(int, cfg.market_open.split(":"))
    ch, cm = map(int, cfg.market_close.split(":"))
    start = ny.replace(hour=oh, minute=om, second=0, microsecond=0) + timedelta(minutes=cfg.skip_first_minutes)
    end = ny.replace(hour=ch, minute=cm, second=0, microsecond=0) - timedelta(minutes=cfg.skip_last_minutes)
    return start <= ny < end


def run_live(cfg: Config | None = None, once: bool = False):
    cfg = cfg or Config()
    broker = PaperBroker(cfg.starting_cash, cfg.slippage_bps, cfg.commission_per_share)
    if STATE_FILE.exists():
        broker.load(STATE_FILE)
        print(f"Resumed from {STATE_FILE}: cash {broker.cash:,.2f}, {len(broker.positions)} positions")
    engine = Engine(broker, cfg)

    while True:
        now = datetime.now(timezone.utc)
        if in_trading_window(now, cfg):
            prices = fetch_yfinance(cfg)
            if len(prices):
                for line in engine.step(prices, now.astimezone(ZoneInfo(cfg.market_tz))):
                    print(f"[{now:%H:%M:%S}Z] {line}")
                broker.save(STATE_FILE)
                print(f"[{now:%H:%M:%S}Z] equity {broker.equity(prices.iloc[-1]):,.2f} "
                      f"cash {broker.cash:,.2f} positions {list(broker.positions)}")
        else:
            print(f"[{now:%H:%M:%S}Z] outside trading window")
        if once:
            return
        time.sleep(cfg.poll_seconds)
