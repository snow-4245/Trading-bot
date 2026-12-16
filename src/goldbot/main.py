from datetime import datetime, timezone
import time

from dotenv import load_dotenv

from .config import Settings
from .alpaca_client import clients, verify_asset, recent_bars
from .currency import get_gbp_usd_rate, gbp_to_usd
from .strategy import latest_long_signal
from .risk import size_long_position
from .execution import submit_paper_bracket


SCAN_INTERVAL_SECONDS = 15 * 60
CLOSED_MARKET_CHECK_SECONDS = 5 * 60
ERROR_RETRY_SECONDS = 60


def scan_once(settings, trading, data):
    """Run one complete scan and, if enabled, submit a guarded paper order."""
    fx = get_gbp_usd_rate()
    capital_usd = gbp_to_usd(settings.capital_gbp, fx)
    risk_budget_usd = capital_usd * settings.risk_fraction
    print(f"Strategy budget: £{settings.capital_gbp:.2f} ~= ${capital_usd:.2f}", flush=True)
    print(f"GBP/USD reference rate: {fx.rate:.5f} ({fx.quote_date}); planned risk cap: ${risk_budget_usd:.2f}", flush=True)

    asset = verify_asset(trading, settings.symbol)
    print(f"Verified {asset.symbol}: tradable={asset.tradable}, fractionable={asset.fractionable}", flush=True)

    bars = recent_bars(data, settings.symbol, feed=settings.data_feed)
    signal = latest_long_signal(bars)
    if signal is None:
        print("No qualifying setup. No order submitted.", flush=True)
        return

    plan = size_long_position(
        capital_usd=capital_usd,
        risk_fraction=settings.risk_fraction,
        entry=signal.entry,
        stop=signal.stop,
        whole_shares=True,
    )
    if plan is None:
        print("Setup found, but position is below minimum or fails risk sizing. Skipping.", flush=True)
        return
    if abs(plan.quantity - round(plan.quantity)) > 1e-9:
        print("Paper bracket execution is restricted to whole shares; no order submitted.", flush=True)
        return

    print(f"Signal: {signal.reason}", flush=True)
    print(f"Reference entry: ${plan.entry:.2f} | stop: ${plan.stop:.2f} | target: ${plan.target:.2f}", flush=True)
    print(f"Quantity: {plan.quantity} | notional estimate: ${plan.notional_usd:.2f} | planned risk: ${plan.risk_usd:.2f}", flush=True)

    if not settings.execute_paper:
        print("DRY RUN: paper execution is disabled; no order submitted.", flush=True)
        return

    order = submit_paper_bracket(
        trading=trading,
        settings=settings,
        plan=plan,
        signal_bar_time=bars.index[-1],
        capital_usd=capital_usd,
        risk_budget_usd=risk_budget_usd,
    )
    print(f"PAPER BRACKET SUBMITTED: order_id={order.id} status={order.status} client_order_id={order.client_order_id}", flush=True)
    print("Check Alpaca for fill status and both attached exit legs.", flush=True)


def main():
    load_dotenv()
    settings = Settings.from_env()
    trading, data = clients(settings)

    print("GLDM paper bot started. Press Ctrl+C to stop.", flush=True)
    print(f"Execution enabled: {settings.execute_paper}; paper-only: {settings.paper_only}", flush=True)
    print(f"Scan interval: {SCAN_INTERVAL_SECONDS // 60} minutes.", flush=True)

    try:
        while True:
            try:
                clock = trading.get_clock()
                if not clock.is_open:
                    next_open = getattr(clock, "next_open", None)
                    print(
                        f"US market is closed. Next open: {next_open}. "
                        f"Checking again in {CLOSED_MARKET_CHECK_SECONDS // 60} minutes.",
                        flush=True,
                    )
                    time.sleep(CLOSED_MARKET_CHECK_SECONDS)
                    continue

                now = datetime.now(timezone.utc).isoformat(timespec="seconds")
                print(f"\n[{now}] Starting GLDM scan.", flush=True)
                scan_once(settings, trading, data)
                print(f"Next scan in {SCAN_INTERVAL_SECONDS // 60} minutes.", flush=True)
                time.sleep(SCAN_INTERVAL_SECONDS)
            except KeyboardInterrupt:
                raise
            except Exception as exc:
                print(f"Scan error: {type(exc).__name__}: {exc}", flush=True)
                print(f"Retrying in {ERROR_RETRY_SECONDS} seconds.", flush=True)
                time.sleep(ERROR_RETRY_SECONDS)
    except KeyboardInterrupt:
        print("\nBot stopped by user. No further orders will be submitted.", flush=True)


if __name__ == "__main__":
    main()
