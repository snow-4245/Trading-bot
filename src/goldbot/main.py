from dotenv import load_dotenv
from .config import Settings
from .alpaca_client import clients, verify_asset, recent_bars
from .currency import get_gbp_usd_rate, gbp_to_usd
from .strategy import latest_long_signal
from .risk import size_long_position

def main():
    load_dotenv()
    settings = Settings.from_env()
    fx = get_gbp_usd_rate()
    capital_usd = gbp_to_usd(settings.capital_gbp, fx)
    risk_budget_usd = capital_usd * settings.risk_fraction
    print(f'Strategy budget: £{settings.capital_gbp:.2f} ~= ${capital_usd:.2f}')
    print(f'GBP/USD reference rate: {fx.rate:.5f} ({fx.quote_date}); planned risk cap: ${risk_budget_usd:.2f}')
    trading, data = clients(settings)
    asset = verify_asset(trading, settings.symbol)
    print(f'Verified {asset.symbol}: tradable={asset.tradable}, fractionable={asset.fractionable}')
    bars = recent_bars(data, settings.symbol, feed=settings.data_feed)
    signal = latest_long_signal(bars)
    if signal is None:
        print('No qualifying setup. No order submitted.')
        return
    plan = size_long_position(capital_usd=capital_usd, risk_fraction=settings.risk_fraction, entry=signal.entry, stop=signal.stop)
    if plan is None:
        print('Setup found, but position is below minimum or fails risk sizing. Skipping.')
        return
    if plan.quantity < 1 and not asset.fractionable:
        print(f'{settings.symbol} is not fractionable on this account; fractional quantity required. Skipping.')
        return
    print(f'PAPER SCAN ONLY — {signal.reason}')
    print(f'Entry: ${plan.entry:.2f} | stop: ${plan.stop:.2f} | target: ${plan.target:.2f}')
    print(f'Fractional qty: {plan.quantity} | notional: ${plan.notional_usd:.2f} | planned risk: ${plan.risk_usd:.2f}')
    print('No order was placed. Execution remains excluded pending review and backtesting.')

if __name__ == '__main__': main()
