# Factor / Style Premia

## Overview

Long/short **style factors** harvest persistent return premia documented across decades and asset classes: **Value, Momentum, Carry, Defensive/Quality**. AQR and academic literature show these premia are stronger and more diversifying when combined and applied multi-asset.

## Century evidence (Ilmanen et al. / AQR-style summaries)

| Factor | Approx. Sharpe (across asset classes) |
|--------|----------------------------------------|
| Value | 0.53 |
| Momentum | 0.64 |
| Carry | 0.57 |
| Defensive / Quality | 0.68 |
| Multi-factor equity L/S (long sample) | ~1.1 |

Out-of-sample premia are often ~30% lower than original discovery samples (overfitting + some informed trading), but remain positive on average.

## Why combining factors works
- **Value ↔ Momentum** often negatively correlated
- Multi-style portfolios raise Sharpe vs any single style
- Multi-asset implementation adds breadth (stocks, bonds, FX, commodities)

## Economic intuitions (non-exhaustive)
| Factor | Common explanations |
|--------|---------------------|
| Value | Risk / behavioral overreaction |
| Momentum | Underreaction, trend feedback; crash risk premium |
| Carry | Compensation for crash / skew risk |
| Quality / low-risk | Leverage constraints, behavioral preference for lottery stocks |

## Implementation tips
- Explicit long/short, dollar or beta neutral
- Volatility scale positions
- Account for costs and shorting constraints
- Avoid naive timing; timing models often fail after costs (per century evidence papers)

## Risks
- Multi-year factor droughts (value 2018–2020)
- Momentum crashes in sharp reversals
- Crowding in “smart beta” products
- Data-mining of new “factors” (factor zoo)

## Related
- [trend-following-cta.md](trend-following-cta.md)
- [../hedge-funds/long-short-equity.md](../hedge-funds/long-short-equity.md)
