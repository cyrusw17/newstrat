# newstrat

A compact **quantitative trading strategy research toolkit** — the development
box for doing quant analysis and deep research on many trading strategies.

It gives you the pieces a systematic trader needs to go from *idea* → *tested
strategy*:

- **Data** — daily OHLCV loaders for [Stooq], [Yahoo Finance], plus a
  deterministic **synthetic** generator so research/tests run fully offline.
- **Indicators** — vectorized SMA/EMA, RSI, MACD, Bollinger bands, ATR,
  Donchian channels, rolling z-score.
- **Backtester** — a small, transparent, look-ahead-safe vectorized engine
  with transaction costs.
- **Strategy library** — trend-following and mean-reversion strategies, each
  documented and benchmarked against buy & hold.
- **Confluence** — combinators (ensemble, majority vote, confluence gate,
  regime switch, trend filter, efficiency gate, volatility targeting) for
  trading strategies *together*.
- **Forex + OANDA costs** — a realistic OANDA spread/commission cost model
  (`newstrat/costs.py`), a walk-forward engine (`newstrat/backtest/walkforward.py`),
  and an adaptive FX system (`newstrat/forex.py`).
- **Research** — deep-dive write-ups in
  [`research/strategies.md`](research/strategies.md),
  [`research/high_yield_confluence.md`](research/high_yield_confluence.md) and
  [`research/forex_oanda_walkforward.md`](research/forex_oanda_walkforward.md).

[Stooq]: https://stooq.com
[Yahoo Finance]: https://finance.yahoo.com

## Quickstart

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt        # or: pip install -e ".[dev]"

# Run the full strategy suite on real SPY data (falls back to synthetic offline)
python scripts/run_backtest.py --symbol SPY --source auto --start 2005-01-01 \
    --plot out/equity_spy.png

# Fully offline, deterministic run (no network needed)
python scripts/run_backtest.py --symbol SYN --source synthetic --plot out/equity.png

# Run one strategy on a specific ticker
python scripts/run_backtest.py --symbol AAPL --source yahoo --strategy sma

# Confluence analysis: strategy correlations + combined strategies
python scripts/confluence_analysis.py --symbol SPY --source auto --start 2005-01-01

# Forex walk-forward on OANDA (rolling train, 3-month OOS steps, 2018->2024)
python scripts/forex_walkforward.py --start 2017-01-01 --end 2024-12-31 \
    --universe extended --account spread_only --target-vol 0.10 --max-leverage 3.0

# Pure forward test on unseen 2025-2026 (walk-forward trains on trailing data only)
python scripts/forex_walkforward.py --start 2017-01-01 --end 2026-07-16 --oos-start 2025-01-01

# Other asset classes with the matched style (FX->mean-rev, commodities/crypto->trend)
python scripts/forex_walkforward.py --asset-class commodities --end 2026-07-16 --oos-start 2025-01-01

# Diversified multi-asset book (FX mean-reversion + commodities trend)
python scripts/multiasset_forwardtest.py --end 2026-07-16 --oos-start 2025-01-01

# Leveraged, risk-managed (OANDA 50:1): risk <=8%/trade via ATR sizing + hard stop
python scripts/forex_walkforward.py --asset-class fx --start 2017-01-01 --end 2026-07-16 \
    --sizing risk --risk-per-trade 0.03 --stop-loss 0.08 --max-leverage 50 --oos-start 2025-01-01
```

Available strategy keys: `buy_and_hold`, `sma`, `momentum`, `mean_reversion`,
`rsi`, `macd`, `breakout`.

## Library usage

```python
from newstrat.data import load_prices
from newstrat.backtest import Backtester
from newstrat.strategies import SMACrossover, default_suite

prices = load_prices("SPY", start="2010-01-01", source="auto")

bt = Backtester(cost_bps=1.0)
result = bt.run(SMACrossover(fast=50, slow=200), prices)
print(result.summary())

# Compare a whole suite of strategies at once
table = bt.compare(default_suite(), prices)
print(table.sort_values("sharpe", ascending=False))
```

## Project layout

```
newstrat/
  data/          market data loaders (Stooq / Yahoo / synthetic)
  indicators.py  vectorized technical indicators (+ efficiency ratio)
  backtest/      vectorized engine, metrics, and walk-forward runner
  strategies/    documented strategies + confluence combinators
  costs.py       OANDA (and generic) transaction-cost models
  forex.py       FX universe, strategy pool, adaptive selectors
  plotting.py    equity-curve / heatmap charts (headless matplotlib)
scripts/
  run_backtest.py           CLI entry point
  confluence_analysis.py    strategy correlations + combined-strategy study
  forex_walkforward.py      OANDA walk-forward driver (FX / commodities / crypto)
  multiasset_forwardtest.py combined multi-asset walk-forward forward test
research/
  strategies.md               deep research on quant strategies
  high_yield_confluence.md    high-yield strategies & how they combine
  forex_oanda_walkforward.md  FX walk-forward on OANDA (2020-2024)
tests/             pytest unit tests
```

## Results website (GitHub Pages)

A generated results site lives in [`docs/`](docs/) (served by GitHub Pages from the
`docs/` folder). It summarizes the strategies, the tuning iterations, the risk
calculations, the win rate, and the 2025–2026 forward test. Regenerate it with:

```bash
python scripts/build_report.py     # rebuilds docs/index.html + docs/assets/*
```

To publish: in the repo's **Settings → Pages**, set the source to
**Deploy from a branch**, branch `main` (or this PR's branch), folder `/docs`.

## Testing

```bash
pytest -q
```

## Data notes

- `source="auto"` tries **Yahoo Finance**, then **Stooq**, then the
  **synthetic** generator, so it always returns *something*.
- Stooq occasionally serves a JavaScript browser-verification challenge to
  plain HTTP clients; when that happens the loader transparently falls back.
- Stooq tickers are market-suffixed and lowercase (e.g. `spy.us`); Yahoo uses
  bare tickers (e.g. `SPY`).

> ⚠️ Research/education only. Nothing here is investment advice, and past
> backtested performance does not guarantee future results.
