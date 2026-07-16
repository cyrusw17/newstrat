#!/usr/bin/env python3
"""Multi-asset forward test: FX + commodities (+ optional crypto).

Applies the **same walk-forward method** to each asset class with the style that
matches it (FX -> mean reversion, commodities/crypto -> trend), then combines
the per-class portfolios into one diversified, equal-risk multi-asset book.

Crucially this supports a **pure forward test**: pass ``--oos-start 2025-01-01``
to report only 2025-2026 performance while every walk-forward window still
trains on trailing data *only* (never on the future).

Example
-------
    python scripts/multiasset_forwardtest.py --end 2026-07-16 --oos-start 2025-01-01
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from tabulate import tabulate  # noqa: E402

from newstrat.backtest import Backtester, WalkForward  # noqa: E402
from newstrat.backtest.metrics import performance_metrics  # noqa: E402
from newstrat.backtest.walkforward import _count_entries  # noqa: E402
from newstrat import costs as cost_model  # noqa: E402
from newstrat import forex  # noqa: E402

_SELECTORS = {
    "meanrev_gated": forex.make_meanrev_selector,
    "trend_gated": forex.make_trend_selector,
}


def run_class(asset_class, start, end, max_leverage, min_is_sharpe, wf,
              sizing="risk", risk_per_trade=0.03, stop_loss=0.08, target_vol=0.10):
    """Run a whole asset class; return (portfolio_daily_returns, positions_by_instrument)."""
    meta = forex.ASSET_CLASSES[asset_class]
    ppy, cost_mode, mode = meta["periods_per_year"], meta["cost"], meta["mode"]
    make_selector = _SELECTORS[mode]

    per_ret, per_pos = {}, {}
    for pair in meta["pairs"]:
        try:
            prices = forex.load_fx(pair, start=start, end=end, source="auto")
        except Exception as exc:  # noqa: BLE001
            print(f"  ! skip {pair}: {exc}")
            continue
        if len(prices) < 300:
            continue
        if cost_mode == "cfd":
            cbps = cost_model.nonfx_cost_bps(pair)
        else:
            cbps = cost_model.oanda_cost_bps(
                cost_model.normalize_pair(pair), price=float(prices["close"].median()))
        stop = stop_loss if sizing == "risk" else None
        bt = Backtester(cost_bps=cbps, max_leverage=max_leverage, periods_per_year=ppy, stop_loss=stop)
        sel = make_selector(backtester=bt, target_vol=target_vol, max_leverage=max_leverage,
                            min_is_sharpe=min_is_sharpe, sizing=sizing, risk_per_trade=risk_per_trade)
        res = wf.run(prices, sel, bt)
        per_ret[cost_model._nonfx_root(pair) if cost_mode == "cfd" else cost_model.normalize_pair(pair)] = res.returns
        per_pos[pair] = res.position

    if not per_ret:
        return None, {}
    # Equal-risk (1/N) within the class.
    port = pd.DataFrame(per_ret).sort_index().mean(axis=1)
    return port, per_pos


def _summary(name, ret, ppy=252):
    ret = ret.dropna()
    eq = (1.0 + ret).cumprod()
    m = performance_metrics(ret, eq, periods_per_year=ppy)
    q = ret.groupby(ret.index.to_period("Q")).apply(lambda r: (1 + r).prod() - 1.0)
    return {
        "name": name,
        "total_return": m["total_return"],
        "sharpe": m["sharpe"],
        "max_dd": m["max_drawdown"],
        "calmar": m["calmar"],
        "pct_q_pos": float((q > 0).mean()),
    }, q


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Multi-asset walk-forward forward test.")
    p.add_argument("--start", default="2018-01-01")
    p.add_argument("--end", default="2026-07-16")
    p.add_argument("--oos-start", default=None, help="Report metrics for OOS >= this date only.")
    p.add_argument("--target-vol", type=float, default=0.10)
    p.add_argument("--max-leverage", type=float, default=50.0)
    p.add_argument("--min-is-sharpe", type=float, default=0.3)
    p.add_argument("--sizing", default="risk", choices=["vol", "risk"])
    p.add_argument("--risk-per-trade", type=float, default=0.03)
    p.add_argument("--stop-loss", type=float, default=0.08)
    p.add_argument("--classes", nargs="*", default=["fx", "commodities"],
                   help="Asset classes to combine (default fx + commodities).")
    p.add_argument("--outdir", default="out")
    args = p.parse_args(argv)
    os.makedirs(args.outdir, exist_ok=True)

    wf = WalkForward(test_months=3, train_months=12, anchored=False, min_train_months=12)

    class_ret, class_pos = {}, {}
    for ac in args.classes:
        print(f"Running {ac} ...", flush=True)
        # Crypto/commodities need history from 2020; FX from 2017 for warmup.
        cstart = "2017-01-01" if ac.startswith("fx") else "2020-01-01"
        start = min(cstart, args.start)
        port, pos = run_class(ac, start, args.end, args.max_leverage, args.min_is_sharpe, wf,
                              sizing=args.sizing, risk_per_trade=args.risk_per_trade,
                              stop_loss=args.stop_loss, target_vol=args.target_vol)
        if port is not None:
            class_ret[ac] = port
            class_pos[ac] = pos

    # Combine classes equal-weight on common (weekday) calendar.
    combined = pd.DataFrame(class_ret).sort_index()
    if args.oos_start:
        cut = pd.to_datetime(args.oos_start)
        combined = combined[combined.index >= cut]
        print(f"\n[forward test] reporting OOS >= {cut.date()} only.\n")
    # Drop rows where no class trades (e.g. crypto-only weekend rows if mixed).
    multi = combined.mean(axis=1).dropna()

    rows = []
    per_class_q = {}
    for ac in combined.columns:
        s, q = _summary(ac, combined[ac].dropna())
        rows.append(s)
        per_class_q[ac] = q
    ms, mq = _summary("MULTI-ASSET (combined)", multi)
    rows.append(ms)

    print(tabulate(pd.DataFrame(rows).set_index("name"), headers="keys",
                   floatfmt=".4f", tablefmt="github"))

    # Trades/month across all instruments in all classes.
    monthly = None
    for ac, posd in class_pos.items():
        for pair, pos in posd.items():
            if args.oos_start:
                pos = pos[pos.index >= pd.to_datetime(args.oos_start)]
            sign = np.sign(pos).fillna(0.0)
            entries = ((sign != sign.shift(1).fillna(0.0)) & (sign != 0.0)).astype(int)
            tpm = entries.groupby(entries.index.to_period("M")).sum()
            monthly = tpm if monthly is None else monthly.add(tpm, fill_value=0)
    avg_tpm = float(monthly.dropna().mean()) if monthly is not None else float("nan")

    print(f"\nMulti-asset OOS Sharpe: {ms['sharpe']:.2f} | "
          f"quarters positive: {ms['pct_q_pos']:.0%} | "
          f"avg trades/month: {avg_tpm:.1f}")

    print("\n=== Multi-asset quarterly returns ===\n")
    qtbl = (mq * 100).round(2).to_frame("return_%")
    print(tabulate(qtbl, headers=["quarter", "return_%"], floatfmt=".2f", tablefmt="github"))

    # Chart
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    eq = (1.0 + multi).cumprod()
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.plot(eq.index, eq.values, color="C0", linewidth=1.7, label="Multi-asset (FX + commodities)")
    for ac in combined.columns:
        ce = (1.0 + combined[ac].dropna()).cumprod()
        ax.plot(ce.index, ce.values, linewidth=1.0, alpha=0.6, label=ac)
    lo, hi = multi.index.min().year, multi.index.max().year
    ax.set_title(f"Multi-asset walk-forward - out-of-sample equity ({lo}-{hi})")
    ax.set_ylabel("Growth of $1")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    path = os.path.join(args.outdir, "multiasset_equity.png")
    fig.savefig(path, dpi=130)
    print(f"\nSaved multi-asset equity -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
