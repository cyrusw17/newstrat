#!/usr/bin/env python3
"""Confluence analysis: how do strategies combine?

This script quantifies which strategies work well *together* by:

1. Backtesting each base strategy and measuring the pairwise correlation of
   their (net) daily returns - low/negative correlation = good diversifiers.
2. Backtesting a set of *combined* strategies (ensemble, vote, confluence
   gate, regime switch, vol-targeted ensemble) and comparing their
   risk-adjusted performance against the base strategies and buy & hold.

Outputs a correlation table + heatmap and a performance table + equity chart.

Example
-------
    python scripts/confluence_analysis.py --symbol SPY --source auto \
        --start 2005-01-01 --outdir out
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd  # noqa: E402
from tabulate import tabulate  # noqa: E402

from newstrat.backtest import Backtester  # noqa: E402
from newstrat.data import load_prices  # noqa: E402
from newstrat import strategies as sl  # noqa: E402

_ORDERED_COLS = [
    "total_return", "cagr", "ann_vol", "sharpe", "sortino",
    "max_drawdown", "calmar", "win_rate", "exposure", "trades",
]


def _metrics_table(results):
    table = pd.DataFrame({r.name: r.metrics for r in results}).T
    cols = [c for c in _ORDERED_COLS if c in table.columns]
    return table[cols]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Strategy confluence analysis.")
    p.add_argument("--symbol", default="SPY")
    p.add_argument("--source", default="auto", choices=["auto", "stooq", "yahoo", "synthetic"])
    p.add_argument("--start", default="2005-01-01")
    p.add_argument("--end", default=None)
    p.add_argument("--cost-bps", type=float, default=1.0)
    p.add_argument("--max-leverage", type=float, default=3.0, help="Cap for vol-targeted overlays.")
    p.add_argument("--outdir", default="out")
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args(argv)

    os.makedirs(args.outdir, exist_ok=True)
    pd.set_option("display.width", 200)

    print(f"Loading {args.symbol!r} (source={args.source!r}) ...", flush=True)
    prices = load_prices(args.symbol, args.start, args.end, source=args.source, seed=args.seed)
    print(f"  {len(prices)} bars, {prices.index.min().date()} -> {prices.index.max().date()}\n")

    bt = Backtester(cost_bps=args.cost_bps, max_leverage=args.max_leverage)

    # --- 1. Base strategies + return correlations --------------------------
    base = [s for s in sl.default_suite() if s.name != "Buy & Hold"]
    base_results = [bt.run(s, prices) for s in base]
    ret_df = pd.DataFrame({r.name: r.returns for r in base_results}).dropna()
    corr = ret_df.corr()

    print("=== Pairwise correlation of strategy daily returns ===\n")
    print(tabulate(corr, headers="keys", floatfmt=".2f", tablefmt="github"))

    # Average correlation of each strategy against the others (diversification).
    avg_corr = (corr.sum() - 1.0) / (len(corr) - 1)
    print("\nAverage correlation vs. peers (lower = better diversifier):")
    print(tabulate(avg_corr.sort_values().to_frame("avg_corr"), floatfmt=".3f", tablefmt="github"))

    # Best (lowest-correlation) pairs - natural confluence candidates.
    pairs = []
    cols = list(corr.columns)
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            pairs.append((cols[i], cols[j], corr.iloc[i, j]))
    pairs.sort(key=lambda x: x[2])
    print("\nLowest-correlation pairs (best diversification):")
    for a, b, c in pairs[:5]:
        print(f"  {c:+.2f}  {a}  +  {b}")

    # --- 2. Combined ("confluence") strategies -----------------------------
    combos = sl.confluence_suite()
    combo_results = [bt.run(s, prices) for s in combos]
    bh = bt.run(sl.BuyAndHold(), prices)

    perf = _metrics_table([bh] + base_results + combo_results)
    perf = perf.sort_values("sharpe", ascending=False)

    print("\n=== Performance: base vs. combined strategies (sorted by Sharpe) ===\n")
    print(tabulate(perf, headers="keys", floatfmt=".4f", tablefmt="github"))

    # --- 3. Artifacts ------------------------------------------------------
    from newstrat.plotting import plot_correlation_heatmap, plot_equity_curves

    heat = os.path.join(args.outdir, "confluence_correlation.png")
    plot_correlation_heatmap(corr, title=f"{args.symbol}: base strategy return correlations", outfile=heat)
    print(f"\nSaved correlation heatmap -> {heat}")

    curves = os.path.join(args.outdir, "confluence_equity.png")
    plot_equity_curves(
        [bh] + combo_results,
        title=f"{args.symbol}: buy & hold vs. combined strategies",
        outfile=curves,
    )
    print(f"Saved combined-strategy equity curves -> {curves}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
