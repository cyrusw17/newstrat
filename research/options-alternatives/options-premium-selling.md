# Options Premium Selling

## Overview

Strategies that collect option premium (theta) and/or benefit from IV compression, typically with defined risk. High **probability of small wins**, with occasional large losses — opposite payoff of trend following.

## Core strategies

### Covered call / cash-secured put (“Wheel”)
1. Sell cash-secured puts on names you want to own.
2. If assigned, sell covered calls against shares.
3. Repeat. Income + acquisition-at-discount framing.

### Iron condor
- Sell OTM call spread + OTM put spread (same expiry).
- Profit if underlying stays between short strikes.
- Best when IV is elevated vs expected move and market is range-bound.
- Exit rules often used: 21 DTE management to reduce gamma risk.

### Short strangle / straddle (undefined or wider risk)
- Higher credit, higher tail risk; professionals often hedge or define risk.

## When premium selling “does well”
- Realized volatility < implied volatility for extended periods
- Range-bound equity/index regimes
- Post-event IV crush

## Risks (why many accounts blow up)
- Volatility spikes (COVID Mar 2020, etc.)
- Gap risk through short strikes
- Selling too close to expiry (gamma)
- Overleverage on high-probability trades

## Realistic expectations
- Attractive **monthly income optics** can hide left-tail risk.
- Long-run return depends on crash frequency and sizing discipline.
- Often used as **one sleeve**, not the whole portfolio.

## Related
- [volatility-arbitrage.md](volatility-arbitrage.md)
- [crypto-funding-arbitrage.md](crypto-funding-arbitrage.md)
