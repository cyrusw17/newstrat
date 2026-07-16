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
  regime switch, volatility targeting) for trading strategies *together*.
- **Research** — deep-dive write-ups in
  [`research/strategies.md`](research/strategies.md) and
  [`research/high_yield_confluence.md`](research/high_yield_confluence.md).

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
  indicators.py  vectorized technical indicators
  backtest/      vectorized engine + performance metrics
  strategies/    documented trading strategies + a default suite
  plotting.py    equity-curve charts (headless matplotlib)
scripts/
  run_backtest.py         CLI entry point
  confluence_analysis.py  strategy correlations + combined-strategy study
research/
  strategies.md              deep research on quant strategies
  high_yield_confluence.md   high-yield strategies & how they combine
tests/             pytest unit tests
```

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
