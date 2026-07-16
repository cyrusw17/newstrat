#!/usr/bin/env python3
"""Command-line entry point for running newstrat backtests.

Examples
--------
Run the full default strategy suite on synthetic data (fully offline)::

    python scripts/run_backtest.py --symbol SYN --source synthetic

Run a single strategy on real data from Stooq::

    python scripts/run_backtest.py --symbol SPY.US --source stooq --strategy sma

Compare the default suite and save an equity-curve chart::

    python scripts/run_backtest.py --source auto --plot out/equity.png
"""
from __future__ import annotations

import argparse
import os
import sys

# Allow running as a plain script (``python scripts/run_backtest.py``).
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd  # noqa: E402
from tabulate import tabulate  # noqa: E402

from newstrat.backtest import Backtester  # noqa: E402
from newstrat.data import load_prices  # noqa: E402
from newstrat import strategies as strat_lib  # noqa: E402


def _build_strategies(names):
    if not names:
        return strat_lib.default_suite()
    out = []
    for n in names:
        if n not in strat_lib.REGISTRY:
            raise SystemExit(
                f"unknown strategy {n!r}; choose from: {', '.join(strat_lib.REGISTRY)}"
            )
        out.append(strat_lib.REGISTRY[n]())
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Run newstrat backtests.")
    p.add_argument("--symbol", default="SPY.US", help="Ticker (e.g. SPY.US for Stooq).")
    p.add_argument("--source", default="auto", choices=["auto", "stooq", "yahoo", "synthetic"])
    p.add_argument("--start", default="2010-01-01")
    p.add_argument("--end", default=None)
    p.add_argument("--strategy", action="append", help="Strategy key (repeatable). Default: full suite.")
    p.add_argument("--cost-bps", type=float, default=1.0, help="Transaction cost in bps of turnover.")
    p.add_argument("--plot", default=None, help="Path to save an equity-curve PNG.")
    p.add_argument("--seed", type=int, default=42, help="Seed for synthetic data.")
    args = p.parse_args(argv)

    pd.set_option("display.float_format", lambda v: f"{v:,.4f}")

    print(f"Loading {args.symbol!r} from source={args.source!r} ...", flush=True)
    prices = load_prices(args.symbol, args.start, args.end, source=args.source, seed=args.seed)
    print(f"  {len(prices)} bars, {prices.index.min().date()} -> {prices.index.max().date()}\n")

    strategies = _build_strategies(args.strategy)
    bt = Backtester(cost_bps=args.cost_bps)
    results = [bt.run(s, prices) for s in strategies]

    table = pd.DataFrame({r.name: r.metrics for r in results}).T
    ordered_cols = [
        "total_return", "cagr", "ann_vol", "sharpe", "sortino",
        "max_drawdown", "calmar", "win_rate", "exposure", "trades",
    ]
    table = table[[c for c in ordered_cols if c in table.columns]]
    table = table.sort_values("sharpe", ascending=False)

    print("Performance summary (sorted by Sharpe):\n")
    print(tabulate(table, headers="keys", floatfmt=",.4f", tablefmt="github"))

    if args.plot:
        from newstrat.plotting import plot_equity_curves

        os.makedirs(os.path.dirname(os.path.abspath(args.plot)), exist_ok=True)
        plot_equity_curves(results, title=f"{args.symbol} - strategy equity curves", outfile=args.plot)
        print(f"\nSaved equity-curve chart -> {args.plot}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
