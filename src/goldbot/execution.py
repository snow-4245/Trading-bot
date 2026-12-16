"""Guarded Alpaca paper-only bracket-order submission."""
from hashlib import sha256
from decimal import Decimal, ROUND_HALF_UP

from alpaca.trading.enums import OrderClass, OrderSide, QueryOrderStatus, TimeInForce
from alpaca.trading.requests import (
    GetOrdersRequest,
    LimitOrderRequest,
    StopLossRequest,
    TakeProfitRequest,
)


def _price(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def submit_paper_bracket(*, trading, settings, plan, signal_bar_time,
                         capital_usd: float, risk_budget_usd: float):
    """Submit one limit-entry DAY bracket, only through our paper=True client."""
    if not settings.paper_only or not settings.execute_paper:
        raise RuntimeError("Paper execution is disabled; set BOT_EXECUTE_PAPER=true to opt in")
    if settings.symbol != "GLDM":
        raise RuntimeError("Execution is restricted to GLDM")
    if settings.base_url != "https://paper-api.alpaca.markets":
        raise RuntimeError("Refusing to submit outside the exact Alpaca paper endpoint")
    if not getattr(trading, "_goldbot_paper_verified", False):
        raise RuntimeError("Trading client was not created by the paper-only client factory")

    if plan.quantity <= 0 or plan.notional_usd <= 0:
        raise RuntimeError("Invalid position size")
    if abs(plan.quantity - round(plan.quantity)) > 1e-9:
        raise RuntimeError("Bracket execution is restricted to whole-share quantities")
    if plan.notional_usd > capital_usd + 0.01:
        raise RuntimeError("Order notional exceeds the configured capital budget")
    if plan.risk_usd > risk_budget_usd + 0.0001:
        raise RuntimeError("Planned stop risk exceeds the configured risk budget")

    account = trading.get_account()
    if (getattr(account, "trading_blocked", False)
            or getattr(account, "account_blocked", False)
            or getattr(account, "trade_suspended_by_user", False)):
        raise RuntimeError("Alpaca account is blocked or trading is suspended")

    if not trading.get_clock().is_open:
        raise RuntimeError("US market is closed; no order submitted")

    if any(position.symbol == settings.symbol for position in trading.get_all_positions()):
        raise RuntimeError(f"An existing {settings.symbol} position is open; refusing another entry")

    open_orders = trading.get_orders(filter=GetOrdersRequest(
        status=QueryOrderStatus.OPEN, symbols=[settings.symbol], nested=True
    ))
    if open_orders:
        raise RuntimeError(f"An open {settings.symbol} order already exists; refusing duplicate entry")

    stop = _price(plan.stop)
    target = _price(plan.target)
    if not (0 < stop < plan.entry < target):
        raise RuntimeError("Rounded bracket prices are invalid; no order submitted")

    stamp = signal_bar_time.isoformat() if hasattr(signal_bar_time, "isoformat") else str(signal_bar_time)
    digest = sha256(f"{settings.symbol}|{stamp}".encode("utf-8")).hexdigest()[:24]
    request = LimitOrderRequest(
        symbol=settings.symbol,
        qty=plan.quantity,
        limit_price=_price(plan.entry),
        side=OrderSide.BUY,
        time_in_force=TimeInForce.DAY,
        order_class=OrderClass.BRACKET,
        take_profit=TakeProfitRequest(limit_price=target),
        stop_loss=StopLossRequest(stop_price=stop),
        extended_hours=False,
        client_order_id=f"gldm-paper-{digest}",
    )
    return trading.submit_order(order_data=request)
