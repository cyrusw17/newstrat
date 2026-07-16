# Intraday Systematic Strategies

## Overview

Rules-based intraday systems that remove discretionary chart reading. Useful as a research template: combine a **fair-value anchor** (VWAP), a **volatility envelope**, **risk targeting**, and optional **overnight hedges**.

## Example: SPY VWAP + volatility bands (Q1 2025 backtest)

Published educational backtest (EdgeForAlpha):

| Rule | Detail |
|------|--------|
| Signal | Break of vol-adjusted band **with** confirmation above/below VWAP |
| Rebalance | Every 30 minutes |
| Sizing | Target ~2% daily vol; leverage cap 4× |
| Hedge | Fade overnight gaps ≥ ±2% (mean-reversion hedge) |
| Costs | Explicit commissions modeled |

### Reported results (Jan 1 – Mar 31, 2025)

| Metric | Strategy | SPY |
|--------|----------|-----|
| Total return | +8.6% | −5.0% |
| Sharpe (daily) | 2.8 | n/a |
| Max drawdown | −3.4% | −8.2% |
| Winning days | 56% | 42% |
| Avg round-turns / day | ~13 | — |

**Caveats:** One quarter only; not a live audited track record; edge may not persist out of sample.

## Design principles for robust intraday systems
1. **Vol targeting** — size inversely to recent volatility.
2. **Schedule trading** — reduce noise vs tick-by-tick.
3. **Cost realism** — commissions, spread, borrow, market impact.
4. **Regime filters** — skip low-ATR / holiday / midday if research shows negative expectancy.
5. **Walk-forward / OOS** — never trust in-sample Sharpe alone.

## Other systematic intraday families
- Opening-range breakout with RVOL/ATR filters ([ORB](opening-range-breakout.md))
- Intraday mean reversion on IBS / close location (equity ETFs; see Kinlay / Pagonidis research)
- Order-flow imbalance models (HFT; infrastructure-heavy)

## Related
- [vwap-strategies.md](vwap-strategies.md)
- [../quantitative/statistical-arbitrage.md](../quantitative/statistical-arbitrage.md)
