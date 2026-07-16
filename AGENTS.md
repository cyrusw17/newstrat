# AGENTS.md

`newstrat` is a Python quantitative-trading strategy research toolkit. See
`README.md` for the full overview and `research/strategies.md` for strategy
research.

## Cursor Cloud specific instructions

- **Runtime & deps:** Python 3.12. The update script creates a `.venv` and
  installs `requirements.txt`. Always activate it first: `source .venv/bin/activate`.
  Building a `.venv` requires the system package `python3.12-venv` (already
  present on the base image; installed via apt if missing during setup).
- **Standard commands** (run inside the venv):
  - Tests: `pytest -q`
  - Backtest CLI: `python scripts/run_backtest.py --help`
  - Confluence study: `python scripts/confluence_analysis.py --help`
  - Walk-forward on OANDA: `python scripts/forex_walkforward.py --help`
    (rolling train, 3-month OOS steps). `--asset-class {fx,commodities,crypto}`
    sets the universe, annualization (crypto=365d), cost model, and matched
    style (FX->mean-reversion, commodities/crypto->trend). `--oos-start`
    isolates a **pure forward test** (training still uses trailing data only).
  - Multi-asset forward test: `python scripts/multiasset_forwardtest.py --help`.
  - See `research/forex_oanda_walkforward.md`; don't duplicate options here.
- **Forward-testing discipline:** never tune parameters on the `--oos-start`
  window; the walk-forward's per-window selection is allowed (it only sees
  trailing data). Crypto is deliberately excluded from the traded book (a daily
  technical style is unreliable there net of wide CFD costs).
- **Leverage / risk sizing:** OANDA allows 50:1. Use `--sizing risk` with an
  ATR-based `--risk-per-trade` and a *decoupled, wider* `--stop-loss` (e.g.
  3% sizing + 8% hard stop). Keep the hard stop > sizing risk — a stop set *at*
  the sizing risk chops mean-reversion trades before they revert and roughly
  halves the Sharpe. Risk rules: ≤8% per trade, keep max drawdown < 30%.
- **Rebuild the results site** after material changes: `python scripts/build_report.py`
  (regenerates `docs/`). It uses the leveraged risk-managed config by default.
- **No long-running service.** This is a library + CLI, not a server. The
  "run" step is executing `scripts/run_backtest.py`; there is nothing to keep
  alive and no port to expose.
- **Market data is network-dependent and flaky — this is expected:**
  - `--source auto` tries Yahoo (`yfinance`), then Stooq, then a deterministic
    synthetic generator, so it never hard-fails on a network issue.
  - Stooq's plain CSV endpoint often returns a JavaScript proof-of-work
    challenge (HTML, not CSV) to non-browser clients; the loader detects this
    and falls back. Do not treat a Stooq failure as a bug.
  - Yahoo can rate-limit (HTTP 429) intermittently.
  - For **reproducible / offline** work (CI, tests, demos), use
    `--source synthetic` (seeded GBM) — tests rely on this and must never need
    the network.
- **Tickers differ by source:** Yahoo uses bare symbols (`SPY`, `AAPL`); Stooq
  uses lowercase market-suffixed symbols (`spy.us`).
- **Plots are headless:** `newstrat/plotting.py` forces the matplotlib `Agg`
  backend, so `--plot out/foo.png` works without a display. `out/` and `*.png`
  are gitignored.
- **No look-ahead by construction:** the backtester lags positions by one bar
  (`shift(1)`). When adding indicators/strategies, keep them causal (only use
  data up to the current bar) or you will silently introduce look-ahead bias.
