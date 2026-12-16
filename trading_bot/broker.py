"""Broker interface and a local paper broker.

To connect a real paper-trading platform later, subclass Broker and implement the
same methods; the engine never talks to anything else.
"""
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class Position:
    qty: int
    entry: float
    high: float  # high-water mark since entry (for the trailing stop)


class Broker(ABC):
    cash: float
    positions: dict

    @abstractmethod
    def buy(self, symbol: str, qty: int, price: float) -> int:
        """Buy up to qty shares near price. Returns shares actually filled."""

    @abstractmethod
    def sell(self, symbol: str, qty: int, price: float) -> int:
        """Sell qty shares near price. Returns shares actually sold."""

    def equity(self, prices) -> float:
        return self.cash + sum(p.qty * float(prices[s]) for s, p in self.positions.items())


class PaperBroker(Broker):
    def __init__(self, cash: float, slippage_bps: float = 5.0, commission_per_share: float = 0.0):
        self.cash = float(cash)
        self.positions: dict[str, Position] = {}
        self.slippage = slippage_bps / 1e4
        self.commission = commission_per_share
        self.trades: list[dict] = []

    def buy(self, symbol, qty, price):
        fill = price * (1 + self.slippage)
        per_share = fill + self.commission
        qty = min(int(qty), int(self.cash // per_share))
        if qty <= 0:
            return 0
        self.cash -= qty * per_share
        pos = self.positions.get(symbol)
        if pos:
            total = pos.qty + qty
            pos.entry = (pos.entry * pos.qty + fill * qty) / total
            pos.qty = total
            pos.high = max(pos.high, fill)
        else:
            self.positions[symbol] = Position(qty, fill, fill)
        self.trades.append({"side": "buy", "symbol": symbol, "qty": qty, "price": fill})
        return qty

    def sell(self, symbol, qty, price):
        pos = self.positions.get(symbol)
        if not pos:
            return 0
        qty = min(int(qty), pos.qty)
        if qty <= 0:
            return 0
        fill = price * (1 - self.slippage)
        self.cash += qty * (fill - self.commission)
        self.trades.append(
            {"side": "sell", "symbol": symbol, "qty": qty, "price": fill,
             "pnl": (fill - pos.entry) * qty}
        )
        pos.qty -= qty
        if pos.qty == 0:
            del self.positions[symbol]
        return qty

    # --- persistence so the live loop survives restarts ---
    def save(self, path):
        data = {
            "cash": self.cash,
            "positions": {s: asdict(p) for s, p in self.positions.items()},
            "trades": self.trades,
        }
        Path(path).write_text(json.dumps(data, indent=2))

    def load(self, path):
        data = json.loads(Path(path).read_text())
        self.cash = data["cash"]
        self.positions = {s: Position(**p) for s, p in data["positions"].items()}
        self.trades = data.get("trades", [])
