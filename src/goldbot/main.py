from dotenv import load_dotenv

from .config import Settings
from .alpaca_client import clients, verify_asset, recent_bars
from .currency import get_gbp_usd_rate, gbp_to_usd
from .strategy import latest_long_signal
from .risk import size_long_position
from .execution import submit_paper_bracket


def main():
    load_dotenv()
    settings = Settings.from_env()
    fx = get_gbp_usd_rate()
    capital_usd = gbp_to_usd(settings.capital_gbp, fx)
    risk_budget_usd = capital_usd * settings.risk_fraction
    print(f"Strategy budget: £{settings.capital_gbp:.2f} ~= ${capital_usd:.2f}")
    print(f"GBP/USD reference rate: {fx.rate:.5f} ({fx.quote_date}); planned risk cap: ${risk_budget_usd:.2f}")

    trading, data = clients(settings)
    asset = verify_asset(trading, settings.symbol)
    print(f"Verified {asset.symbol}: tradable={asset.tradable}, fractionable={asset.fractionable}")

    bars = recent_bars(data, settings.symbol, feed=settings.data_feed)
    signal = latest_long_signal(bars)
    if signal is None:
        print("No qualifying setup. No order submitted.")
        return

    plan = size_long_position(
        capital_usd=capital_usd,
        risk_fraction=settings.risk_fraction,
        entry=signal.entry,
        stop=signal.stop,
    )
    if plan is None:
        print("Setup found, but position is below minimum or fails risk sizing. Skipping.")
        return
    if not asset.fractionable and abs(plan.quantity - round(plan.quantity)) > 1e-9:
        print(f"{settings.symbol} is not fractionable on this account; whole-share sizing is required. Skipping.")
        return

    print(f"Signal: {signal.reason}")
    print(f"Reference entry: ${plan.entry:.2f} | stop: ${plan.stop:.2f} | target: ${plan.target:.2f}")
    print(f"Quantity: {plan.quantity} | notional estimate: ${plan.notional_usd:.2f} | planned risk: ${plan.risk_usd:.2f}")

    if not settings.execute_paper:
        print("DRY RUN: no order submitted. Set BOT_EXECUTE_PAPER=true in your local .env to enable paper execution.")
        return

    order = submit_paper_bracket(
        trading=trading,
        settings=settings,
        plan=plan,
        signal_bar_time=bars.index[-1],
        capital_usd=capital_usd,
        risk_budget_usd=risk_budget_usd,
    )
    print(f"PAPER BRACKET SUBMITTED: order_id={order.id} status={order.status} client_order_id={order.client_order_id}")
    print("Paper submission accepted; check Alpaca for fill status and both attached exit legs.")


if __name__ == "__main__":
    main()
