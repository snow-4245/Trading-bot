import argparse

from .backtest import run_backtest
from .config import Config
from .data import load_csv, synthetic_prices
from .live import run_live


def main():
    p = argparse.ArgumentParser(prog="trading_bot")
    sub = p.add_subparsers(dest="cmd", required=True)

    bt = sub.add_parser("backtest", help="walk-forward backtest")
    bt.add_argument("--csv", help="CSV of closes: first column timestamps, one column per ticker")
    bt.add_argument("--synthetic", action="store_true", help="use random synthetic data (plumbing check only)")

    lv = sub.add_parser("live", help="run the market-hours loop with the local paper broker")
    lv.add_argument("--once", action="store_true", help="run a single cycle and exit")

    args = p.parse_args()
    cfg = Config()

    if args.cmd == "backtest":
        if args.csv:
            prices = load_csv(args.csv)
        elif args.synthetic:
            prices = synthetic_prices(cfg.universe)
        else:
            p.error("provide --csv or --synthetic")
        r = run_backtest(prices, cfg)
        for k in ("final_equity", "return_pct", "max_drawdown_pct", "trades", "closed_trades", "win_rate_pct"):
            print(f"{k:>18}: {r[k]:,.2f}")
    else:
        run_live(cfg, once=args.once)


if __name__ == "__main__":
    main()
