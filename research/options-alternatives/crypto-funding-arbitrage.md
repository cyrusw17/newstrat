# Crypto Funding-Rate & Basis Arbitrage

## Overview

Market-neutral crypto strategies that harvest **perpetual futures funding** and/or **futures basis** rather than directional coin bets. Among the more durable “carry” approaches in digital assets when execution and custody are solid.

## Core trades

### Funding-rate arbitrage (cash-and-carry style)
- When funding is persistently positive: **long spot + short perp** → collect funding while delta-hedged.
- When funding negative: reverse (short spot / long perp) if borrow allows.

### Cross-venue funding spread
- Long on venue with low/negative funding, short on venue with high funding.
- Leg risk and transfer frictions are the hard part.

### Basis / calendar
- Trade dated futures vs spot when basis is rich/cheap relative to fair carry.

## Why it has attracted professional capital
- Conceptually market-neutral
- Yield can be attractive in bullish speculative regimes (high positive funding)
- Scales with infrastructure (not discretionary chart reading)

## Risks
- Exchange / custody / counterparty failure
- Imperfect hedge (basis blows out during stress)
- Funding regime flips
- Liquidation engines, auto-deleveraging
- Operational complexity (multi-venue, capital efficiency)

## Portfolio role
Often run as a **background yield sleeve** alongside smaller directional or vol books — similar to how multi-strat funds stack uncorrelated engines.

## Related
- [options-premium-selling.md](options-premium-selling.md)
- [../quantitative/factor-premia.md](../quantitative/factor-premia.md) (carry concept cousin)
