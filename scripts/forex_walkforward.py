#!/usr/bin/env python3
"""Forex walk-forward research on OANDA (2020-2024).

Builds an adaptive, confluence-based FX system and validates it out-of-sample:

* Universe: major FX pairs (see ``newstrat.forex.MAJOR_PAIRS``).
* Costs: realistic OANDA spread (+ optional commission) per pair.
* Method: anchored **walk-forward** — train on history from 2020, trade the
  next 3 months out-of-sample, roll forward to end-2024. Each window
  re-selects a volatility-targeted confluence ensemble from a diverse pool.
* Portfolio: equal-risk blend across pairs (each pair vol-targeted).

Reports out-of-sample performance, per-quarter returns, and average trades per
month, and saves charts.

Example
-------
    python scripts/forex_walkforward.py --start 2020-01-01 --end 2024-12-31 \
        --account spread_only --target-vol 0.10 --outdir out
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


def _trades_per_month(position: pd.Series) -> pd.Series:
    sign = np.sign(position).fillna(0.0)
    prev = sign.shift(1).fillna(0.0)
    entries = ((sign != prev) & (sign != 0.0)).astype(int)
    return entries.groupby(entries.index.to_period("M")).sum()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Forex walk-forward on OANDA.")
    # Data starts in 2017 so the rolling 12-month train warms up before the
    # first out-of-sample quarter in 2018 (extend earlier for more history).
    p.add_argument("--start", default="2017-01-01")
    p.add_argument("--end", default="2024-12-31")
    p.add_argument("--source", default="auto", choices=["auto", "yahoo", "stooq", "synthetic"])
    p.add_argument("--account", default="spread_only", choices=["spread_only", "core"])
    p.add_argument("--test-months", type=int, default=3)
    p.add_argument("--min-train-months", type=int, default=12)
    p.add_argument("--anchored", action="store_true", default=False)
    p.add_argument("--rolling", dest="anchored", action="store_false")
    p.add_argument("--train-months", type=int, default=12, help="Rolling train length (if --rolling).")
    p.add_argument("--target-vol", type=float, default=0.10)
    p.add_argument("--max-leverage", type=float, default=3.0,
                   help="Leverage cap (e.g. 50 for OANDA 50:1).")
    p.add_argument("--sizing", default="vol", choices=["vol", "risk"],
                   help="Position sizing: 'vol' (volatility target) or 'risk' (%-per-trade via ATR stop).")
    p.add_argument("--risk-per-trade", type=float, default=0.02,
                   help="Fraction of capital targeted per trade for ATR-based sizing (risk sizing).")
    p.add_argument("--atr-mult", type=float, default=2.0, help="ATR stop distance multiple (risk sizing).")
    p.add_argument("--stop-loss", type=float, default=None,
                   help="Hard per-trade stop (fraction). Defaults to --risk-per-trade; set higher than "
                        "the sizing risk so it only backstops the tail (preserves mean-reversion edge).")
    p.add_argument("--top-k", type=int, default=5)
    p.add_argument("--min-sharpe", type=float, default=0.3)
    p.add_argument("--mode", default=None,
                   choices=["topk", "style_balanced", "style_sharpe", "style_pick",
                            "regime", "dual_regime", "meanrev_tf", "meanrev_range",
                            "meanrev_gated", "trend_gated", "adaptive", "trend_only", "meanrev_only"],
                   help="Selection method (default: per asset-class, else meanrev_gated).")
    p.add_argument("--min-is-sharpe", type=float, default=0.3, help="Sit out a pair-window below this in-sample Sharpe.")
    p.add_argument("--er-threshold", type=float, default=0.35, help="ER split between range/trend (dual_regime).")
    p.add_argument("--er-window", type=int, default=20, help="Efficiency-ratio lookback (meanrev_range).")
    p.add_argument("--er-max", type=float, default=1.0, help="Max ER to allow mean-reversion trades (1.0 = off).")
    p.add_argument("--trend-scale", type=float, default=0.0, help="Exposure scale during trends (meanrev_range).")
    p.add_argument("--band", type=float, default=0.0, help="Trend-filter neutral band (fraction, meanrev_tf).")
    p.add_argument("--follow-trend", type=float, default=0.0, help="Position to take with the trend when a fade is blocked.")
    p.add_argument("--tf-window", type=int, default=100, help="Trend-filter lookback (meanrev_tf).")
    p.add_argument("--pairs", nargs="*", default=None, help="Override the pair list.")
    p.add_argument("--universe", default="extended", choices=["majors", "extended", "all"],
                   help="FX universe: majors, extended (majors + EURGBP,EURJPY), or all (+GBPJPY).")
    p.add_argument("--asset-class", default=None,
                   choices=["fx", "fx_majors", "commodities", "crypto"],
                   help="Run a whole asset class (sets pairs, annualization, and cost model). "
                        "Overrides --universe. Same strategy/method for all classes.")
    p.add_argument("--outdir", default="out")
    p.add_argument("--oos-start", default=None,
                   help="Report portfolio metrics only for OOS dates >= this (e.g. 2025-01-01 "
                        "to isolate a pure forward test). Training is unaffected.")
    args = p.parse_args(argv)

    os.makedirs(args.outdir, exist_ok=True)
    _universe = {"majors": forex.MAJOR_PAIRS, "extended": forex.EXTENDED_PAIRS, "all": forex.ALL_PAIRS}
    if args.asset_class:
        meta = forex.ASSET_CLASSES[args.asset_class]
        pairs = args.pairs or meta["pairs"]
        periods_per_year = meta["periods_per_year"]
        cost_mode = meta["cost"]
        mode = args.mode or meta["mode"]
    else:
        pairs = args.pairs or _universe[args.universe]
        periods_per_year = 252
        cost_mode = "oanda_fx"
        mode = args.mode or "meanrev_gated"
    args.mode = mode
    print(f"Asset class: {args.asset_class or 'fx'} | {len(pairs)} instruments | "
          f"{periods_per_year} periods/yr | cost={cost_mode} | mode={mode}")

    wf = WalkForward(
        test_months=args.test_months,
        train_months=args.train_months,
        anchored=args.anchored,
        min_train_months=args.min_train_months,
    )

    per_pair_returns = {}
    per_pair_positions = {}
    pair_rows = []

    for pair in pairs:
        if cost_mode == "cfd":
            norm = cost_model._nonfx_root(pair)
        else:
            norm = cost_model.normalize_pair(pair)
        try:
            prices = forex.load_fx(pair, start=args.start, end=args.end, source=args.source)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! skip {pair}: {exc}")
            continue
        if len(prices) < 300:
            print(f"  ! skip {pair}: only {len(prices)} bars")
            continue

        if cost_mode == "cfd":
            cbps = cost_model.nonfx_cost_bps(pair, account=args.account)
        else:
            med_price = float(prices["close"].median())
            cbps = cost_model.oanda_cost_bps(norm, price=med_price, account=args.account)
        stop = None
        if args.sizing == "risk":
            stop = args.stop_loss if args.stop_loss is not None else args.risk_per_trade
        bt = Backtester(cost_bps=cbps, max_leverage=args.max_leverage,
                        periods_per_year=periods_per_year, stop_loss=stop)

        if args.mode == "topk":
            selector = forex.make_confluence_selector(
                backtester=bt, top_k=args.top_k, min_sharpe=args.min_sharpe,
                target_vol=args.target_vol, max_leverage=args.max_leverage,
            )
        elif args.mode == "regime":
            selector = forex.make_regime_selector(
                backtester=bt, target_vol=args.target_vol, max_leverage=args.max_leverage,
            )
        elif args.mode == "meanrev_tf":
            selector = forex.make_trendfiltered_meanrev_selector(
                backtester=bt, target_vol=args.target_vol, max_leverage=args.max_leverage,
                tf_window=args.tf_window, band=args.band, follow_trend=args.follow_trend,
            )
        elif args.mode == "meanrev_range":
            selector = forex.make_ranging_meanrev_selector(
                backtester=bt, target_vol=args.target_vol, max_leverage=args.max_leverage,
                er_window=args.er_window, er_max=args.er_max, trend_scale=args.trend_scale,
            )
        elif args.mode == "dual_regime":
            selector = forex.make_dual_regime_selector(
                backtester=bt, target_vol=args.target_vol, max_leverage=args.max_leverage,
                er_window=args.er_window, er_threshold=args.er_threshold,
            )
        elif args.mode == "meanrev_gated":
            selector = forex.make_meanrev_selector(
                backtester=bt, target_vol=args.target_vol, max_leverage=args.max_leverage,
                min_is_sharpe=args.min_is_sharpe, er_window=args.er_window,
                er_max=(args.er_max if args.er_max < 0.999 else None),
                sizing=args.sizing, risk_per_trade=args.risk_per_trade, atr_mult=args.atr_mult,
            )
        elif args.mode == "adaptive":
            selector = forex.make_adaptive_selector(
                backtester=bt, target_vol=args.target_vol, max_leverage=args.max_leverage,
                min_is_sharpe=args.min_is_sharpe,
            )
        elif args.mode == "trend_gated":
            selector = forex.make_trend_selector(
                backtester=bt, target_vol=args.target_vol, max_leverage=args.max_leverage,
                min_is_sharpe=args.min_is_sharpe,
                sizing=args.sizing, risk_per_trade=args.risk_per_trade, atr_mult=args.atr_mult,
            )
        else:
            styles = {
                "style_balanced": ("trend", "meanrev"),
                "style_sharpe": ("trend", "meanrev"),
                "style_pick": ("trend", "meanrev"),
                "trend_only": ("trend",),
                "meanrev_only": ("meanrev",),
            }[args.mode]
            weighting = {
                "style_sharpe": "sharpe", "style_pick": "pick",
            }.get(args.mode, "equal")
            selector = forex.make_style_balanced_selector(
                backtester=bt, target_vol=args.target_vol, max_leverage=args.max_leverage,
                style_weighting=weighting, styles=styles,
            )
        res = wf.run(prices, selector, bt)

        per_pair_returns[norm] = res.returns
        per_pair_positions[norm] = res.position
        m = res.metrics
        pair_rows.append({
            "pair": norm,
            "cost_bps/side": round(cbps, 3),
            "oos_return": m["total_return"],
            "cagr": m["cagr"],
            "sharpe": m["sharpe"],
            "max_dd": m["max_drawdown"],
            "calmar": m["calmar"],
            "%win_q": m["pct_windows_positive"],
            "trades": m["trades"],
        })
        print(f"  {norm}: OOS Sharpe {m['sharpe']:.2f}, return {m['total_return']:+.1%}, "
              f"maxDD {m['max_drawdown']:.1%}, trades {m['trades']}")

    if not per_pair_returns:
        raise SystemExit("no pairs produced results")

    # --- Portfolio: equal-risk (1/N) blend across pairs -------------------
    ret_df = pd.DataFrame(per_pair_returns).sort_index()
    positions_for_trades = per_pair_positions
    if args.oos_start:
        cut = pd.to_datetime(args.oos_start)
        ret_df = ret_df[ret_df.index >= cut]
        positions_for_trades = {k: v[v.index >= cut] for k, v in per_pair_positions.items()}
        print(f"\n[forward test] reporting portfolio metrics for OOS >= {cut.date()} only.")
    port_ret = ret_df.mean(axis=1).dropna()          # 1/N portfolio
    port_equity = (1.0 + port_ret).cumprod()
    port_metrics = performance_metrics(port_ret, port_equity, periods_per_year=periods_per_year)

    # Total trades/month across all pairs.
    monthly = None
    for norm, pos in positions_for_trades.items():
        tpm = _trades_per_month(pos)
        monthly = tpm if monthly is None else monthly.add(tpm, fill_value=0)
    monthly = monthly.dropna()
    avg_tpm = float(monthly.mean())

    # Per-quarter portfolio returns.
    q_ret = port_ret.groupby(port_ret.index.to_period("Q")).apply(lambda r: (1 + r).prod() - 1.0)
    pct_q_pos = float((q_ret > 0).mean())

    # --- Report -----------------------------------------------------------
    print("\n=== Per-pair out-of-sample results ===\n")
    pair_tbl = pd.DataFrame(pair_rows).set_index("pair")
    print(tabulate(pair_tbl, headers="keys", floatfmt=".4f", tablefmt="github"))

    oos_lo, oos_hi = port_ret.index.min().date(), port_ret.index.max().date()
    print(f"\n=== Portfolio (equal-risk across pairs), OUT-OF-SAMPLE {oos_lo} -> {oos_hi} ===\n")
    summary = {
        "total_return": port_metrics["total_return"],
        "CAGR": port_metrics["cagr"],
        "ann_vol": port_metrics["ann_vol"],
        "Sharpe": port_metrics["sharpe"],
        "Sortino": port_metrics["sortino"],
        "max_drawdown": port_metrics["max_drawdown"],
        "Calmar": port_metrics["calmar"],
        "win_rate(day)": port_metrics.get("win_rate", float("nan")),
        "pct_quarters_positive": pct_q_pos,
        "avg_trades_per_month": avg_tpm,
    }
    print(tabulate(pd.Series(summary).to_frame("value"), floatfmt=".4f", tablefmt="github"))

    print("\n=== Out-of-sample quarterly returns ===\n")
    q_tbl = q_ret.to_frame("return")
    q_tbl["return_%"] = (q_tbl["return"] * 100).round(2)
    print(tabulate(q_tbl[["return_%"]], headers=["quarter", "return_%"], floatfmt=".2f", tablefmt="github"))

    print(f"\nAvg trades/month: {avg_tpm:.1f} (target >= 10)   "
          f"| quarters positive: {pct_q_pos:.0%}   "
          f"| OOS Sharpe: {port_metrics['sharpe']:.2f}")

    # --- Per-trade risk check (pooled across instruments, reported window) ---
    from newstrat.backtest.metrics import trade_stats
    all_worst = []
    pooled_n = pooled_win = 0
    for norm, pos in positions_for_trades.items():
        rr = per_pair_returns[norm]
        if args.oos_start:
            rr = rr[rr.index >= pd.to_datetime(args.oos_start)]
        st = trade_stats(pos, rr)
        if st["trades"] > 0:
            all_worst.append(st["worst_trade"])
            pooled_n += st["trades"]
            pooled_win += round(st["win_rate"] * st["trades"])
    if pooled_n:
        _stop_ref = (args.stop_loss if args.stop_loss is not None else args.risk_per_trade) \
            if args.sizing == "risk" else None
        cap_txt = f"(stop -{_stop_ref:.0%})" if _stop_ref else "(vol-target sizing)"
        print(f"Risk check: per-trade win rate {pooled_win / pooled_n:.1%} | "
              f"worst single-instrument trade {min(all_worst):.1%} {cap_txt} | "
              f"portfolio max drawdown {port_metrics['max_drawdown']:.1%} (target > -30%)")

    # --- Charts -----------------------------------------------------------
    from newstrat.plotting import matplotlib  # noqa: F401
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(11, 6))
    ax.plot(port_equity.index, port_equity.values, color="C0", linewidth=1.6, label="FX confluence portfolio")
    ax.set_title(f"OANDA FX confluence portfolio - out-of-sample equity ({oos_lo.year}-{oos_hi.year})")
    ax.set_ylabel("Growth of $1")
    ax.set_xlabel("Date")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")
    fig.tight_layout()
    eq_path = os.path.join(args.outdir, "fx_portfolio_equity.png")
    fig.savefig(eq_path, dpi=130)
    print(f"\nSaved portfolio equity -> {eq_path}")

    fig2, ax2 = plt.subplots(figsize=(11, 5))
    colors = ["C2" if v > 0 else "C3" for v in q_ret.values]
    ax2.bar([str(p) for p in q_ret.index], q_ret.values * 100, color=colors)
    ax2.axhline(0, color="black", linewidth=0.8)
    ax2.set_title(f"OANDA FX confluence portfolio - out-of-sample quarterly returns ({oos_lo.year}-{oos_hi.year})")
    ax2.set_ylabel("Return (%)")
    ax2.tick_params(axis="x", rotation=45, labelsize=8)
    fig2.tight_layout()
    q_path = os.path.join(args.outdir, "fx_quarterly_returns.png")
    fig2.savefig(q_path, dpi=130)
    print(f"Saved quarterly returns -> {q_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
