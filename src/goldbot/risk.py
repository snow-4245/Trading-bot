from dataclasses import dataclass
from math import floor


@dataclass(frozen=True)
class PositionPlan:
    quantity: float
    notional_usd: float
    risk_usd: float
    entry: float
    stop: float
    target: float


def size_long_position(*, capital_usd: float, risk_fraction: float,
                       entry: float, stop: float, reward_risk: float = 2.0,
                       min_notional_usd: float = 1.0,
                       whole_shares: bool = False) -> PositionPlan | None:
    """Size a long position; optionally restrict quantity to whole shares.

    Fees, spread, slippage and gaps are excluded; planned stop risk is not a
    guaranteed maximum realised loss.
    """
    if capital_usd <= 0 or not 0 < risk_fraction <= 0.01:
        raise ValueError("Invalid capital or risk fraction")
    if entry <= 0 or stop <= 0 or stop >= entry or reward_risk <= 0:
        return None
    per_share_risk = entry - stop
    risk_budget = capital_usd * risk_fraction
    qty_by_risk = risk_budget / per_share_risk
    qty_by_capital = capital_usd / entry
    raw_qty = min(qty_by_risk, qty_by_capital)
    qty = float(floor(raw_qty)) if whole_shares else floor(raw_qty * 1_000_000) / 1_000_000
    notional = qty * entry
    if qty <= 0 or notional < min_notional_usd:
        return None
    actual_risk = qty * per_share_risk
    return PositionPlan(
        quantity=qty,
        notional_usd=round(notional, 2),
        risk_usd=round(actual_risk, 4),
        entry=entry,
        stop=stop,
        target=entry + reward_risk * per_share_risk,
    )
