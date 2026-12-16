"""One-share GLDM paper-order connectivity test.

Submits a DAY limit buy at the latest IEX ask with a protective bracket.
If it has not filled after the short verification window, it cancels the order.
Never uses a live endpoint or live trading client.
"""
import time
from decimal import Decimal, ROUND_HALF_UP

from dotenv import load_dotenv
from alpaca.data.requests import StockLatestQuoteRequest
from alpaca.data.enums import DataFeed
from alpaca.trading.enums import (
    OrderClass, OrderSide, QueryOrderStatus, TimeInForce,
)
from alpaca.trading.requests import (
    GetOrdersRequest, LimitOrderRequest, StopLossRequest, TakeProfitRequest,
)

from goldbot.config import Settings
from goldbot.alpaca_client import clients, verify_asset


def cents(value):
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def main():
    load_dotenv()
    settings = Settings.from_env()

    if not settings.paper_only or not settings.execute_paper:
        raise RuntimeError("Paper execution must be enabled; check BOT_PAPER_ONLY and BOT_EXECUTE_PAPER.")
    if settings.symbol != "GLDM" or settings.base_url != "https://paper-api.alpaca.markets":
        raise RuntimeError("Safety check failed: this test is restricted to GLDM on Alpaca paper.")

    trading, data = clients(settings)
    if not getattr(trading, "_goldbot_paper_verified", False):
        raise RuntimeError("Paper client verification failed.")

    clock = trading.get_clock()
    if not clock.is_open:
        print("US market is closed. No test order submitted.")
        return

    verify_asset(trading, "GLDM")
    if any(p.symbol == "GLDM" for p in trading.get_all_positions()):
        raise RuntimeError("A GLDM position already exists. No test order submitted.")
    existing = trading.get_orders(filter=GetOrdersRequest(
        status=QueryOrderStatus.OPEN, symbols=["GLDM"], nested=True
    ))
    if existing:
        raise RuntimeError("A GLDM order is already open. No test order submitted.")

    quote = data.get_stock_latest_quote(StockLatestQuoteRequest(
        symbol_or_symbols="GLDM", feed=DataFeed.IEX
    ))["GLDM"]
    ask = float(quote.ask_price)
    if ask <= 0:
        raise RuntimeError("Alpaca returned no valid GLDM ask price. No order submitted.")

    entry = cents(ask)
    stop = cents(entry * 0.98)
    target = cents(entry * 1.02)
    if not (0 < stop < entry < target):
        raise RuntimeError("Could not construct valid bracket prices.")

    request = LimitOrderRequest(
        symbol="GLDM",
        qty=1,
        limit_price=entry,
        side=OrderSide.BUY,
        time_in_force=TimeInForce.DAY,
        order_class=OrderClass.BRACKET,
        take_profit=TakeProfitRequest(limit_price=target),
        stop_loss=StopLossRequest(stop_price=stop),
        extended_hours=False,
        client_order_id=f"gldm-paper-connectivity-{int(time.time())}",
    )

    print(f"Submitting ONE SHARE of GLDM to Alpaca PAPER at limit ${entry:.2f}.")
    print(f"Paper endpoint: {settings.base_url}")
    print(f"Attached bracket: stop ${stop:.2f}; target ${target:.2f}.")
    order = trading.submit_order(order_data=request)
    print(f"Alpaca accepted the order request. Order ID: {order.id}")
    status = getattr(order.status, "value", order.status)
    print(f"Initial status: {status}")

    time.sleep(5)
    latest = trading.get_order_by_id(order.id)
    status = str(getattr(latest.status, "value", latest.status)).lower()
    print(f"Status after 5 seconds: {status}")

    if status in {"new", "accepted", "pending_new", "partially_filled"}:
        trading.cancel_order_by_id(order.id)
        print("Cancellation requested for any unfilled remainder.")
        time.sleep(2)
        latest = trading.get_order_by_id(order.id)
        status = str(getattr(latest.status, "value", latest.status)).lower()
        print(f"Final order status: {status}")

    if status == "filled":
        print("The one-share paper test FILLED. A one-share virtual GLDM position may now be open.")
        print("Check the Alpaca PAPER dashboard before running the strategy bot.")
    elif status in {"canceled", "cancelled"}:
        print("The order was accepted and then canceled without a full fill.")
    else:
        print("Check this order in the Alpaca PAPER dashboard before doing anything else.")


if __name__ == "__main__":
    main()
