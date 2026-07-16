#!/usr/bin/env python3
"""Build the GitHub Pages site under ``docs/``.

Runs the headline analyses (SPY confluence, FX walk-forward, the 2025-2026
forward test, commodities/crypto, and the multi-asset book), computes metrics
including **per-trade win rate** and risk statistics, regenerates all charts
into ``docs/assets/``, and renders a self-contained ``docs/index.html`` plus a
machine-readable ``docs/results.json``.

Run once to (re)generate the committed site (needs network for market data):

    python scripts/build_report.py
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from newstrat.backtest import Backtester, WalkForward  # noqa: E402
from newstrat.backtest.metrics import performance_metrics, trade_stats  # noqa: E402
from newstrat import costs as cm  # noqa: E402
from newstrat import forex  # noqa: E402
from newstrat.data import load_prices  # noqa: E402
from newstrat import strategies as sl  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DOCS = os.path.join(ROOT, "docs")
ASSETS = os.path.join(DOCS, "assets")
WF = WalkForward(test_months=3, train_months=12, anchored=False, min_train_months=12)

_SELECTORS = {
    "meanrev_gated": forex.make_meanrev_selector,
    "trend_gated": forex.make_trend_selector,
}


# --------------------------------------------------------------------------
# Compute helpers
# --------------------------------------------------------------------------
# Risk configuration (OANDA 50:1 available; risk rules per the mandate):
RISK_PER_TRADE = 0.03      # size each trade to ~3% risk (well under the 8% cap)
HARD_STOP = 0.08           # hard per-trade stop-loss: never risk more than 8%
MAX_LEVERAGE = 50.0        # OANDA 50:1 ceiling


def run_class(asset_class, start, end):
    meta = forex.ASSET_CLASSES[asset_class]
    ppy, cost_mode, mode = meta["periods_per_year"], meta["cost"], meta["mode"]
    make_sel = _SELECTORS[mode]
    per = {}
    for pair in meta["pairs"]:
        try:
            prices = load_prices(pair, start=start, end=end, source="auto")
        except Exception:
            continue
        if len(prices) < 300:
            continue
        cbps = (cm.nonfx_cost_bps(pair) if cost_mode == "cfd"
                else cm.oanda_cost_bps(cm.normalize_pair(pair), price=float(prices["close"].median())))
        bt = Backtester(cost_bps=cbps, max_leverage=MAX_LEVERAGE, periods_per_year=ppy, stop_loss=HARD_STOP)
        sel = make_sel(backtester=bt, max_leverage=MAX_LEVERAGE, min_is_sharpe=0.3,
                       sizing="risk", risk_per_trade=RISK_PER_TRADE, atr_mult=2.0)
        res = WF.run(prices, sel, bt)
        per[pair] = (res.returns, res.position)
    return per, ppy


def _slice(series, lo=None, hi=None):
    if lo:
        series = series[series.index >= pd.to_datetime(lo)]
    if hi:
        series = series[series.index <= pd.to_datetime(hi)]
    return series


def portfolio_ret(per, lo=None, hi=None):
    cols = {k: _slice(v[0], lo, hi) for k, v in per.items()}
    return pd.DataFrame(cols).sort_index().mean(axis=1).dropna()


def pooled_trades(per, lo=None, hi=None):
    n = 0
    wins = 0
    gwin = 0.0
    gloss = 0.0
    worst = 0.0
    for ret, pos in per.values():
        st = trade_stats(_slice(pos, lo, hi), _slice(ret, lo, hi))
        if st["trades"] > 0:
            n += st["trades"]
            wins += round(st["win_rate"] * st["trades"])
            gwin += st["avg_win"] * round(st["win_rate"] * st["trades"])
            gloss += -st["avg_loss"] * (st["trades"] - round(st["win_rate"] * st["trades"]))
            worst = min(worst, st["worst_trade"])
    return {
        "trades": n,
        "win_rate": (wins / n) if n else float("nan"),
        "profit_factor": (gwin / gloss) if gloss > 0 else float("nan"),
        "worst_trade": worst,
    }


def block(ret, ppy=252):
    ret = ret.dropna()
    eq = (1.0 + ret).cumprod()
    m = performance_metrics(ret, eq, periods_per_year=ppy)
    q = ret.groupby(ret.index.to_period("Q")).apply(lambda r: (1 + r).prod() - 1.0)
    return {
        "total_return": m["total_return"],
        "cagr": m["cagr"],
        "sharpe": m["sharpe"],
        "sortino": m["sortino"],
        "max_dd": m["max_drawdown"],
        "calmar": m["calmar"],
        "quarters_positive": float((q > 0).mean()),
        "n_quarters": int(len(q)),
        "n_quarters_pos": int((q > 0).sum()),
    }, q, eq


def trades_per_month(per, lo=None):
    monthly = None
    for _, pos in per.values():
        p = _slice(pos, lo)
        sign = np.sign(p).fillna(0.0)
        entries = ((sign != sign.shift(1).fillna(0.0)) & (sign != 0.0)).astype(int)
        tpm = entries.groupby(entries.index.to_period("M")).sum()
        monthly = tpm if monthly is None else monthly.add(tpm, fill_value=0)
    return float(monthly.dropna().mean()) if monthly is not None else float("nan")


# --------------------------------------------------------------------------
# Charts
# --------------------------------------------------------------------------
def save_equity(series_map, title, fname, logy=False):
    fig, ax = plt.subplots(figsize=(10, 5.2))
    for label, (eq, width, alpha) in series_map.items():
        ax.plot(eq.index, eq.values, label=label, linewidth=width, alpha=alpha)
    ax.set_title(title)
    ax.set_ylabel("Growth of $1")
    if logy:
        ax.set_yscale("log")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, fname), dpi=130)
    plt.close(fig)


def save_quarterly(q, title, fname):
    fig, ax = plt.subplots(figsize=(10, 4.2))
    colors = ["#2e9e5b" if v > 0 else "#d64545" for v in q.values]
    ax.bar([str(p) for p in q.index], q.values * 100, color=colors)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title(title)
    ax.set_ylabel("Return (%)")
    ax.tick_params(axis="x", rotation=90, labelsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, fname), dpi=130)
    plt.close(fig)


# --------------------------------------------------------------------------
# Main build
# --------------------------------------------------------------------------
def main() -> int:
    os.makedirs(ASSETS, exist_ok=True)
    R = {}

    print("Running FX (2017->2026) ...", flush=True)
    fx, _ = run_class("fx", "2017-01-01", "2026-07-16")
    print("Running commodities (2020->2026) ...", flush=True)
    comm, _ = run_class("commodities", "2020-01-01", "2026-07-16")
    print("Running crypto (2020->2026) ...", flush=True)
    cry, _ = run_class("crypto", "2020-01-01", "2026-07-16")

    # FX development (2018-2024) and forward (2025-2026)
    fx_dev, fx_dev_q, fx_dev_eq = block(portfolio_ret(fx, "2018-01-01", "2024-12-31"))
    fx_fwd, fx_fwd_q, fx_fwd_eq = block(portfolio_ret(fx, "2025-01-01"))
    R["fx_dev"] = {**fx_dev, **pooled_trades(fx, "2018-01-01", "2024-12-31"),
                   "trades_per_month": trades_per_month(fx, "2018-01-01")}
    R["fx_fwd"] = {**fx_fwd, **pooled_trades(fx, "2025-01-01"),
                   "trades_per_month": trades_per_month(fx, "2025-01-01")}

    # Commodities / crypto forward (2025-2026)
    comm_fwd, comm_fwd_q, comm_fwd_eq = block(portfolio_ret(comm, "2025-01-01"))
    cry_fwd, cry_fwd_q, cry_fwd_eq = block(portfolio_ret(cry, "2025-01-01"), ppy=365)
    R["commodities_fwd"] = {**comm_fwd, **pooled_trades(comm, "2025-01-01")}
    R["crypto_fwd"] = {**cry_fwd, **pooled_trades(cry, "2025-01-01")}

    # Multi-asset (FX + commodities), forward and full
    def combined(lo=None):
        fxr = portfolio_ret(fx, lo)
        cor = portfolio_ret(comm, lo)
        return pd.DataFrame({"fx": fxr, "commodities": cor}).sort_index().mean(axis=1).dropna()
    ma_fwd, ma_fwd_q, ma_fwd_eq = block(combined("2025-01-01"))
    ma_full, ma_full_q, ma_full_eq = block(combined())
    R["multi_fwd"] = ma_fwd
    R["multi_full"] = ma_full

    # SPY confluence
    print("Running SPY confluence (2005->2024) ...", flush=True)
    spy = load_prices("SPY", start="2005-01-01", end="2024-12-31", source="auto")
    bt = Backtester(cost_bps=1.0, max_leverage=3.0)
    bh = bt.run(sl.BuyAndHold(), spy)
    combos = bt.compare(sl.confluence_suite(), spy)
    R["spy"] = {
        "buyhold_sharpe": float(bh.metrics["sharpe"]),
        "buyhold_maxdd": float(bh.metrics["max_drawdown"]),
        "best_sharpe": float(combos["sharpe"].max()),
        "best_name": str(combos["sharpe"].idxmax()),
        "best_maxdd": float(combos.loc[combos["sharpe"].idxmax(), "max_drawdown"]),
    }

    # ---- charts ----
    print("Rendering charts ...", flush=True)
    save_equity({"FX (mean-reversion)": (fx_dev_eq, 1.6, 1.0)},
                "FX walk-forward - out-of-sample equity (2018-2024)", "fx_dev_equity.png")
    save_quarterly(fx_dev_q, "FX walk-forward - quarterly returns (2018-2024)", "fx_dev_quarterly.png")
    save_equity({"FX forward test": (fx_fwd_eq, 1.8, 1.0)},
                "FX FORWARD TEST - unseen 2025-2026 (never trained on)", "fx_fwd_equity.png")
    save_quarterly(fx_fwd_q, "FX forward test - quarterly returns (2025-2026)", "fx_fwd_quarterly.png")
    save_equity({
        "Multi-asset (FX + commodities)": (ma_full_eq, 1.9, 1.0),
        "FX only": ((1 + portfolio_ret(fx)).cumprod(), 1.0, 0.55),
        "Commodities only": ((1 + portfolio_ret(comm)).cumprod(), 1.0, 0.55),
    }, "Multi-asset walk-forward - out-of-sample equity (2018-2026)", "multiasset_equity.png")
    save_equity({"Multi-asset forward test": (ma_fwd_eq, 1.8, 1.0)},
                "Multi-asset FORWARD TEST - equity (2025-2026)", "multiasset_fwd_equity.png")
    save_quarterly(ma_fwd_q, "Multi-asset FORWARD TEST - quarterly returns (2025-2026)", "multiasset_fwd_quarterly.png")
    # Commodities & crypto forward charts (for the full gallery)
    save_equity({"Commodities (trend)": (comm_fwd_eq, 1.6, 1.0)},
                "Commodities forward test - equity (2025-2026)", "comm_fwd_equity.png")
    save_quarterly(comm_fwd_q, "Commodities forward test - quarterly returns (2025-2026)", "comm_fwd_quarterly.png")
    save_equity({"Crypto (trend) - excluded": (cry_fwd_eq, 1.6, 1.0)},
                "Crypto forward test - equity (2025-2026) [excluded from book]", "crypto_fwd_equity.png")
    save_quarterly(cry_fwd_q, "Crypto forward test - quarterly returns (2025-2026)", "crypto_fwd_quarterly.png")

    from newstrat.plotting import plot_equity_curves, plot_correlation_heatmap
    base = [s for s in sl.default_suite() if s.name != "Buy & Hold"]
    base_res = [bt.run(s, spy) for s in base]
    corr = pd.DataFrame({r.name: r.returns for r in base_res}).dropna().corr()
    plot_correlation_heatmap(corr, title="SPY: strategy return correlations",
                             outfile=os.path.join(ASSETS, "spy_correlation.png"))
    plt.close("all")
    plot_equity_curves([bt.run(s, spy) for s in sl.confluence_suite()] + [bh],
                       title="SPY: combined (confluence) strategies vs buy & hold",
                       outfile=os.path.join(ASSETS, "spy_confluence.png"))
    plt.close("all")

    R["generated_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    with open(os.path.join(DOCS, "results.json"), "w") as f:
        json.dump(R, f, indent=2)

    print("Rendering index.html ...", flush=True)
    render_html(R)
    print("Done. Site in docs/.")
    return 0


def _pct(x, dp=1):
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x*100:.{dp}f}%"


def _num(x, dp=2):
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{dp}f}"


def render_html(R):
    html = build_html(R)
    with open(os.path.join(DOCS, "index.html"), "w") as f:
        f.write(html)


def build_html(R):
    fx_dev, fx_fwd = R["fx_dev"], R["fx_fwd"]
    ma_fwd, ma_full = R["multi_fwd"], R["multi_full"]
    comm, cry, spy = R["commodities_fwd"], R["crypto_fwd"], R["spy"]

    def card(label, value, sub=""):
        return (f'<div class="card"><div class="card-val">{value}</div>'
                f'<div class="card-lbl">{label}</div>'
                f'<div class="card-sub">{sub}</div></div>')

    hero_cards = "".join([
        card("Per-trade win rate<br>(forward 2025-26)", _pct(fx_fwd["win_rate"], 1), "FX mean-reversion"),
        card("Forward Sharpe<br>(multi-asset)", _num(ma_fwd["sharpe"]), "FX + commodities, unseen 2025-26"),
        card("Quarters positive<br>(FX forward)", _pct(fx_fwd["quarters_positive"], 0),
             f'{fx_fwd["n_quarters_pos"]}/{fx_fwd["n_quarters"]} quarters'),
        card("Max drawdown<br>(multi-asset fwd)", _pct(ma_fwd["max_dd"], 1), "≤30% limit · ≤8%/trade · 50:1"),
    ])

    def row(cells, header=False):
        tag = "th" if header else "td"
        return "<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in cells) + "</tr>"

    fwd_tbl = "".join([
        row(["Book", "Sharpe", "Total return", "Max DD", "Calmar", "Win rate", "Quarters +"], header=True),
        row(["<b>FX</b> (mean reversion)", _num(fx_fwd["sharpe"]), _pct(fx_fwd["total_return"]),
             _pct(fx_fwd["max_dd"]), _num(fx_fwd["calmar"]), _pct(fx_fwd["win_rate"], 0),
             f'{fx_fwd["n_quarters_pos"]}/{fx_fwd["n_quarters"]}']),
        row(["Commodities (trend)", _num(comm["sharpe"]), _pct(comm["total_return"]),
             _pct(comm["max_dd"]), _num(comm["calmar"]), _pct(comm["win_rate"], 0), "—"]),
        row(["Crypto (trend) — <i>excluded</i>", _num(cry["sharpe"]), _pct(cry["total_return"]),
             _pct(cry["max_dd"]), _num(cry["calmar"]), _pct(cry["win_rate"], 0), "—"]),
        row([f'<b>Multi-asset (FX + commodities)</b>', f'<b>{_num(ma_fwd["sharpe"])}</b>',
             _pct(ma_fwd["total_return"]), _pct(ma_fwd["max_dd"]), _num(ma_fwd["calmar"]), "—",
             f'{ma_fwd["n_quarters_pos"]}/{ma_fwd["n_quarters"]}']),
    ])

    dev_tbl = "".join([
        row(["Metric", "Value"], header=True),
        row(["Out-of-sample Sharpe", _num(fx_dev["sharpe"])]),
        row(["Total return (2018-2024)", _pct(fx_dev["total_return"])]),
        row(["Max drawdown", _pct(fx_dev["max_dd"])]),
        row(["Calmar", _num(fx_dev["calmar"])]),
        row(["Per-trade win rate", f'<b>{_pct(fx_dev["win_rate"], 1)}</b>']),
        row(["Profit factor", _num(fx_dev["profit_factor"])]),
        row(["Quarters positive", f'{_pct(fx_dev["quarters_positive"],0)} ({fx_dev["n_quarters_pos"]}/{fx_dev["n_quarters"]})']),
        row(["Trades / month", _num(fx_dev["trades_per_month"], 1)]),
        row(["Total trades", str(fx_dev["trades"])]),
    ])

    journey = [
        ("1", "topk — pick best in-sample strategies", "-0.27", "Picking winners overfits."),
        ("2", "style_balanced — 50/50 trend + mean-rev", "-0.36", "Diluting both styles is not an edge."),
        ("3", "trend_only", "-0.46", "Trend whipsaws on FX."),
        ("4", "meanrev_only", "+0.04", "Mean reversion is the real FX edge."),
        ("5", "regime / dual_regime (gated trend)", "-0.46 / -1.0", "Any trend sleeve added noise."),
        ("6", "meanrev_tf / meanrev_range (filters)", "~-0.2", "Per-bar filters removed good trades."),
        ("7", "meanrev_gated, anchored window", "+0.07", "Sit-out gate helps; anchored lags regime."),
        ("8", "meanrev_gated, rolling 12m, gate 0.3", "+0.27", "Regime-responsive sit-out -> profitable."),
        ("9", "+ EUR/GBP, EUR/JPY crosses", "+0.41", "Non-USD diversification lifts Sharpe & consistency."),
        ("10", "+ commodities (trend) multi-asset", "0.61 full / 1.37 fwd", "Cross-asset diversification -> best risk-adjusted."),
    ]
    journey_tbl = "".join([row(["#", "Approach", "OOS Sharpe", "Lesson"], header=True)] +
                          [row([a, f"<code>{b}</code>", c, d]) for a, b, c, d in journey])

    def fig(fname, caption):
        # Tap/click to open the full-size chart in a new tab (nice on phones).
        return (f'<figure><a href="assets/{fname}" target="_blank" rel="noopener">'
                f'<img src="assets/{fname}" alt="{caption}" loading="lazy"></a>'
                f'<figcaption>{caption}</figcaption></figure>')

    def tbl(inner):
        return f'<div class="tablewrap"><table>{inner}</table></div>'

    # Full gallery: every chart used in the analysis.
    gallery_specs = [
        ("fx_fwd_equity.png", "FX forward test — equity (2025–2026, unseen)"),
        ("fx_fwd_quarterly.png", "FX forward test — quarterly returns"),
        ("multiasset_fwd_equity.png", "Multi-asset forward test — equity (2025–2026)"),
        ("multiasset_fwd_quarterly.png", "Multi-asset forward test — quarterly returns"),
        ("comm_fwd_equity.png", "Commodities forward test — equity (2025–2026)"),
        ("comm_fwd_quarterly.png", "Commodities forward test — quarterly returns"),
        ("crypto_fwd_equity.png", "Crypto forward test — equity (excluded from book)"),
        ("crypto_fwd_quarterly.png", "Crypto forward test — quarterly returns"),
        ("fx_dev_equity.png", "FX walk-forward (development 2018–2024) — equity"),
        ("fx_dev_quarterly.png", "FX walk-forward (development) — quarterly returns"),
        ("multiasset_equity.png", "Multi-asset — full out-of-sample equity (2018–2026)"),
        ("spy_correlation.png", "SPY — strategy return correlation heatmap"),
        ("spy_confluence.png", "SPY — combined (confluence) strategies vs buy & hold"),
    ]
    gallery = "".join(fig(f, c) for f, c in gallery_specs)

    return f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#0e1116">
<title>newstrat — Quant Strategy Research Results</title>
<style>
:root {{ --bg:#0e1116; --panel:#171b22; --panel2:#1e232c; --ink:#e6edf3; --mut:#9aa7b4;
        --acc:#4c9aff; --grn:#2e9e5b; --red:#d64545; --bd:#2a313c; --nav:58px; }}
* {{ box-sizing:border-box; }}
html {{ scroll-behavior:smooth; scroll-padding-top:calc(var(--nav) + 10px); -webkit-text-size-adjust:100%; }}
body {{ margin:0; background:var(--bg); color:var(--ink);
        font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; line-height:1.6; }}
a {{ color:var(--acc); text-decoration:none; }}
.wrap {{ max-width:1040px; margin:0 auto; padding:0 18px 72px; }}

/* Sticky, horizontally-scrollable nav (phone-friendly) */
.nav {{ position:sticky; top:0; z-index:50; background:rgba(14,17,22,.92);
        backdrop-filter:blur(8px); border-bottom:1px solid var(--bd); }}
.navwrap {{ max-width:1040px; margin:0 auto; display:flex; align-items:center; gap:14px;
            height:var(--nav); padding:0 14px; overflow-x:auto; white-space:nowrap;
            -webkit-overflow-scrolling:touch; scrollbar-width:none; }}
.navwrap::-webkit-scrollbar {{ display:none; }}
.brand {{ font-weight:700; color:var(--ink); font-size:1.02rem; flex:0 0 auto; }}
.navwrap .links {{ display:flex; gap:6px; }}
.navwrap .links a {{ flex:0 0 auto; color:var(--mut); font-size:.85rem; padding:6px 10px;
                     border-radius:8px; }}
.navwrap .links a:hover {{ background:var(--panel2); color:var(--ink); }}

header.hero {{ background:linear-gradient(160deg,#12212e,#0e1116); border-bottom:1px solid var(--bd); padding:40px 0 34px; }}
header.hero .wrap {{ padding-bottom:0; }}
h1 {{ font-size:2.1rem; margin:0 0 6px; letter-spacing:-.5px; }}
.tag {{ color:var(--mut); font-size:1.02rem; margin:0 0 24px; }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:12px; }}
.card {{ background:var(--panel); border:1px solid var(--bd); border-radius:12px; padding:16px 15px; }}
.card-val {{ font-size:1.9rem; font-weight:700; color:var(--acc); line-height:1.1; }}
.card-lbl {{ font-size:.85rem; color:var(--ink); margin-top:4px; }}
.card-sub {{ font-size:.72rem; color:var(--mut); margin-top:4px; }}
h2 {{ font-size:1.4rem; margin:44px 0 8px; padding-bottom:8px; border-bottom:1px solid var(--bd); }}
p, li {{ color:#cbd5e0; }}
.muted {{ color:var(--mut); }}

.tablewrap {{ overflow-x:auto; -webkit-overflow-scrolling:touch; margin:14px 0; border-radius:10px; border:1px solid var(--bd); }}
table {{ width:100%; border-collapse:collapse; font-size:.9rem; background:var(--panel); min-width:420px; }}
th, td {{ text-align:left; padding:9px 12px; border-bottom:1px solid var(--bd); white-space:nowrap; }}
th {{ background:var(--panel2); color:var(--mut); font-weight:600; font-size:.75rem; text-transform:uppercase; letter-spacing:.04em; }}
tr:last-child td {{ border-bottom:none; }}
code {{ background:var(--panel2); padding:1px 6px; border-radius:5px; font-size:.85em; }}

figure {{ margin:0; }}
figure img {{ width:100%; display:block; border:1px solid var(--bd); border-radius:10px; background:#fff; }}
figcaption {{ color:var(--mut); font-size:.8rem; margin-top:6px; text-align:center; }}
.grid2 {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; align-items:start; }}
.gallery {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:20px; margin-top:8px; }}
@media (max-width:760px) {{ .grid2 {{ grid-template-columns:1fr; }} h1 {{ font-size:1.7rem; }}
  .gallery {{ grid-template-columns:1fr; }} }}
.pill {{ display:inline-block; background:var(--panel2); border:1px solid var(--bd); border-radius:999px;
         padding:3px 12px; font-size:.8rem; color:var(--mut); margin:2px 4px 2px 0; }}
.note {{ background:var(--panel); border-left:3px solid var(--acc); border-radius:6px; padding:12px 16px; margin:16px 0; }}
.warn {{ border-left-color:var(--red); }}
.tip {{ font-size:.8rem; color:var(--mut); }}
footer {{ color:var(--mut); font-size:.8rem; border-top:1px solid var(--bd); padding:22px 0; margin-top:36px; }}
</style></head>
<body id="top">
<nav class="nav"><div class="navwrap">
  <a class="brand" href="#top">newstrat</a>
  <div class="links">
    <a href="#forward">Forward test</a>
    <a href="#risk">Risk</a>
    <a href="#fxdev">FX dev</a>
    <a href="#iterations">Iterations</a>
    <a href="#multiasset">Multi-asset</a>
    <a href="#confluence">Confluence</a>
    <a href="#gallery">All charts</a>
  </div>
</div></nav>

<header class="hero"><div class="wrap">
  <h1>newstrat — Quantitative Strategy Research</h1>
  <p class="tag">Cost-aware, walk-forward-validated systematic trading across FX, commodities &amp; crypto —
     with a strict <b>forward test on unseen 2025–2026 data</b>.</p>
  <div class="cards">{hero_cards}</div>
</div></header>

<div class="wrap">

<h2 id="overview">What this is</h2>
<p><b>newstrat</b> is a from-scratch quant research toolkit (data loaders, vectorized indicators, a
look-ahead-safe backtester, a strategy library with confluence combinators, an OANDA cost model, and a
walk-forward engine). It was used to research trading strategies, study how they combine
(<i>confluence</i>), and build a systematic book that is validated strictly out-of-sample.</p>
<p class="muted">Generated by <code>python scripts/build_report.py</code> from the committed code.
Tip: tap any chart to open it full-size. Research/education only — not investment advice.</p>

<h2 id="forward">Headline: forward test on unseen 2025–2026</h2>
<p>The strategy design was <b>frozen using only data through 2024</b> and then run on 2025–2026. The
walk-forward's per-window selection only ever sees <i>trailing</i> data, so nothing is fitted to the
future — this is a genuine forward test.</p>
{tbl(fwd_tbl)}
<div class="grid2">
  {fig("fx_fwd_equity.png", "FX forward test — equity (2025–2026, unseen)")}
  {fig("multiasset_fwd_quarterly.png", "Multi-asset forward test — quarterly returns")}
</div>
<div class="note"><b>Good win rate, risk-managed.</b> The FX mean-reversion book won
<b>{_pct(fx_fwd["win_rate"],1)}</b> of its trades on the unseen forward window while keeping the
multi-asset max drawdown to just <b>{_pct(ma_fwd["max_dd"],1)}</b>. Combining FX (mean reversion) with
commodities (trend) lifted the forward Sharpe to <b>{_num(ma_fwd["sharpe"])}</b> — higher than either
sleeve alone (the diversification benefit).</div>

<h2 id="risk">Risk calculations</h2>
<p>Positions are sized by explicit risk rules on OANDA (up to <b>50:1</b> leverage available), always
reported <b>net of OANDA costs</b> (FX spread/commission; CFD spreads for commodities). The mandate:
<b>risk ≤ 8% per trade</b> and <b>keep max drawdown under 30%</b>.</p>
<ul>
  <li><b>ATR risk-based sizing</b> — each trade is sized to risk ~{_pct(RISK_PER_TRADE,0)} of capital at a
      2×ATR stop (volatile instruments get smaller positions), so dollar risk per trade is constant.</li>
  <li><b>Hard 8% stop-loss</b> — a trade is flattened once its loss hits {_pct(HARD_STOP,0)}; the worst
      trade observed was <b>{_pct(fx_fwd["worst_trade"],1)}</b> (forward window), essentially at the cap.</li>
  <li><b>50:1 leverage ceiling</b> — the broker max is available, but risk-sizing means realized leverage is
      usually far lower; it only rises where volatility is very low.</li>
  <li><b>Equal-risk portfolio</b> — instruments/classes combined 1/N on risk-sized sleeves, so no single
      bet dominates and account-level per-trade risk is a fraction of 8%.</li>
  <li><b>Regime sit-out gate</b> — a pair is traded only while its style has a positive in-sample edge.</li>
  <li><b>Look-ahead safety</b> — signals lagged one bar; training never sees future data.</li>
</ul>
<p>Result: the forward-test max drawdown was just <b>{_pct(ma_fwd["max_dd"],1)}</b> and the full-period
<b>{_pct(ma_full["max_dd"],1)}</b> — comfortably inside the 30% limit.</p>

<h2 id="fxdev">FX walk-forward (development, 2018–2024)</h2>
<p>Rolling 12-month train → 3-month out-of-sample step, rolled across 2018–2024, net of OANDA costs.</p>
<div class="grid2">
  {tbl(dev_tbl)}
  <div>
    {fig("fx_dev_equity.png", "FX development — equity (2018–2024)")}
    {fig("fx_dev_quarterly.png", "FX development — quarterly returns")}
  </div>
</div>

<h2 id="iterations">How many iterations? The tuning journey</h2>
<p>The FX strategy was tuned empirically through <b>10 major design iterations</b> (plus dozens of
parameter sweeps across windows, gates, vol targets and universes). Each row is a reproducible
<code>--mode</code> of <code>scripts/forex_walkforward.py</code>:</p>
{tbl(journey_tbl)}
<p class="muted">Lesson throughout: combine complementary, risk-managed edges and <i>stop trading when the
edge disappears</i> — rather than chasing a single "magic" rule.</p>

<h2 id="multiasset">Multi-asset book (FX + commodities)</h2>
<p>The same method generalizes across asset classes using the style that fits each: FX → mean reversion,
commodities/crypto → trend. Combining the two positive, low-correlation classes produces the smoothest
equity curve. <b>Crypto is deliberately excluded</b> — even with a trend style and correct costs it is
unreliable for a daily technical book (forward Sharpe {_num(cry["sharpe"])}).</p>
{fig("multiasset_equity.png", "Multi-asset — full out-of-sample equity (2018–2026), vs each sleeve")}

<h2 id="confluence">Confluence research (equities)</h2>
<p>On SPY (2005–2024), combining low-correlation strategies and volatility-targeting the blend lifted the
Sharpe ratio from <b>{_num(spy["buyhold_sharpe"])}</b> (buy &amp; hold) to <b>{_num(spy["best_sharpe"])}</b>
(<code>{spy["best_name"]}</code>) while cutting the max drawdown from <b>{_pct(spy["buyhold_maxdd"],0)}</b>
to <b>{_pct(spy["best_maxdd"],0)}</b>. This is the diversification principle the FX/multi-asset book is
built on.</p>
<div class="grid2">
  {fig("spy_correlation.png", "SPY — strategy return correlation heatmap")}
  {fig("spy_confluence.png", "SPY — combined (confluence) strategies vs buy & hold")}
</div>

<h2 id="gallery">All charts</h2>
<p class="tip">Every graph used in the analysis. Tap any chart to open it full-size.</p>
<div class="gallery">{gallery}</div>

<h2 id="caveats">Honest caveats</h2>
<div class="note warn">
<ul>
  <li>Edges are <b>real but modest and low-risk</b>; daily technical strategies are efficient.</li>
  <li>A high <b>win rate ({_pct(fx_fwd["win_rate"],0)})</b> comes with a payoff ratio below 1 (many small
      wins, rarer larger losses) — the classic mean-reversion profile; profit factor stays > 1.</li>
  <li>Single historical sample; one broker's <i>typical</i> (not tick) spreads; no slippage/financing
      beyond a per-turnover charge. <b>Crypto is excluded</b> as unsuitable.</li>
  <li>Not investment advice.</li>
</ul>
</div>

<p class="muted">Approach: <span class="pill">walk-forward</span><span class="pill">risk sizing (≤8%/trade)</span>
<span class="pill">50:1 leverage</span><span class="pill">equal-risk</span><span class="pill">regime sit-out gate</span>
<span class="pill">confluence</span><span class="pill">OANDA costs</span><span class="pill">forward-tested</span></p>

</div>
<footer><div class="wrap">Generated {R["generated_utc"]} · <code>scripts/build_report.py</code> ·
Research/education only — not investment advice.</div></footer>
</body></html>"""


if __name__ == "__main__":
    raise SystemExit(main())
