from dataclasses import dataclass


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
                       min_notional_usd: float = 1.0) -> PositionPlan | None:
    """Size a fractional long position, capped by capital and risk budget.

    Returns None when price/stop geometry or minimum order size is unsuitable.
    Fees, spread and slippage are not included yet, so this is a conservative
    planning estimate rather than a guaranteed maximum realised loss.
    """
    if capital_usd <= 0 or not 0 < risk_fraction <= 0.01:
        raise ValueError("Invalid capital or risk fraction")
    if entry <= 0 or stop <= 0 or stop >= entry or reward_risk <= 0:
        return None
    per_share_risk = entry - stop
    risk_budget = capital_usd * risk_fraction
    qty_by_risk = risk_budget / per_share_risk
    qty_by_capital = capital_usd / entry
    qty = min(qty_by_risk, qty_by_capital)
    notional = qty * entry
    if notional < min_notional_usd:
        return None
    actual_risk = qty * per_share_risk
    return PositionPlan(
        quantity=round(qty, 6),
        notional_usd=round(notional, 2),
        risk_usd=round(actual_risk, 4),
        entry=entry,
        stop=stop,
        target=entry + reward_risk * per_share_risk,
    )
