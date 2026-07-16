# Statistical Arbitrage

## Overview

Market-neutral strategies that bet on **relative** price relationships reverting (or occasionally trending) after temporary dislocations. Classic forms: pairs trading, basket residual reversion, and multi-factor residual trading.

## How it works (pairs example)
1. Identify cointegrated / highly related instruments.
2. Estimate hedge ratio (OLS, Kalman filter for time-varying).
3. Trade z-score of spread: long underperformer / short outperformer when z extreme.
4. Exit at mean / opposite threshold; stop on structural break.

## Typical institutional profile

| Feature | Range |
|---------|-------|
| Holding period | 1–20 days |
| Positions | 100–1,000+ |
| Leverage | Often 3–8× |
| Target Sharpe (gross) | 1.0–3.0 |
| Market beta | Near zero |
| Capacity | Moderate (crowding sensitive) |

## Performance notes
- Academic and practitioner systems often show attractive **Sharpe** with modest absolute returns before leverage.
- Example open-source-style backtest (equity pairs + Kalman + costs): ~14% annualized, Sharpe ~1.6, max DD ~−11% (illustrative, not audited).
- Regime filters (HMM) can cut drawdowns during transitions at cost of fewer trades.
- **Aug 2007 quant unwind** remains the cautionary tale: crowded mean-reversion books delever together.

## Edge sources
- Temporary liquidity shocks
- Overreaction to idiosyncratic news
- Index reconstitution / forced flows
- Slow diffusion of information across related names

## Failure modes
- Structural breaks (cointegration dies)
- Crowding and crowded exits
- Rising costs / HFT competition on short horizons
- Factor shocks misinterpreted as residual alpha

## Related
- [../hedge-funds/medallion-stat-arb.md](../hedge-funds/medallion-stat-arb.md)
- [factor-premia.md](factor-premia.md)
