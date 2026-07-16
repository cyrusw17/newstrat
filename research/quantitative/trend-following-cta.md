# Trend Following / CTA (Managed Futures)

## Overview

**Time-series momentum:** buy assets that have been rising, short assets that have been falling, typically on futures/forwards across equities, bonds, FX, and commodities. Core strategy of CTAs (Commodity Trading Advisors) and managed-futures funds.

## Historical evidence

### AQR — “Understanding Managed Futures”
- Hypothetical trend strategy across ~60 futures (1985–2009):
  - Average **single-asset Sharpe ~0.4**
  - **Diversified portfolio Sharpe ~1.4** (illustrates diversification of weak edges)
- Positive risk-adjusted results across nearly all contracts studied

### AQR — “A Century of Evidence on Trend-Following” (1880–2016)
- Time-series momentum profitable across equity indices, fixed income, FX, commodities over ~century
- Average Sharpe per market ~0.4; consistent pre-1985 out-of-sample

### Industry CTA sample (Fuertes et al., ~1987–2015)
- Avg annual return ~7.85%, Sharpe ~0.38
- Trend-exposed clusters outperformed non-trend CTA styles
- Max drawdown in sample ~16% (industry aggregates understate individual fund DD)

### Turtle Traders (1983–84 experiment)
- Dennis/Eckhardt taught systematic breakout trend rules to novices
- Group reportedly earned >$100M over ~4 years — proof that **rules + risk management** can transfer

## Why institutions still allocate
1. **Crisis alpha** — often profits in equity bear markets (convex “smile” vs equities)
2. **Low correlation** to 60/40 portfolios
3. **Scalable** across liquid futures
4. Transparent, mostly rules-based

## Typical implementation parameters
- Lookbacks: ~1–12 months (multi-horizon blend common)
- Volatility targeting / equal risk contribution across markets
- Futures roll / carry awareness
- Hard stops or trailing exits (Turtle-style N-day channels)

## Risks
- Long sideways / choppy markets → death by a thousand cuts
- Large open drawdowns before trends pay
- Crowding and faster mean reversion of simple signals in modern markets
- High dispersion across CTA products (e.g. 2022 category spread of tens of percent)

## Related
- [factor-premia.md](factor-premia.md)
- [../hedge-funds/global-macro.md](../hedge-funds/global-macro.md)
