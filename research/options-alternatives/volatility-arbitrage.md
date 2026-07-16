# Volatility Arbitrage

## Overview

Trade the gap between **implied volatility (IV)** and expected/realized volatility, or relative IV across strikes, tenors, and related underlyings. Can be long-vol or short-vol depending on the mispricing.

## Common approaches
| Approach | Idea |
|----------|------|
| Variance / vol risk premium | Short options when IV embeds rich premium vs realized |
| Long vol when IV too cheap | Buy straddles/strangles ahead of underestimated risk |
| Calendar / diagonal spreads | Term-structure mispricing |
| Dispersion | Index IV rich vs constituents (or reverse) |
| Skew trades | Relative pricing of puts vs calls |

## Link to famous desks
- Specialized vol/relative-value teams inside multi-strategy platforms
- Market makers (Citadel Securities, Virtu) monetize microstructure + vol continuously (different business from directional hedge funds)

## Risk
- Short vol: small steady gains, rare catastrophic losses
- Long vol: bleed from theta if event doesn’t realize
- Model risk (wrong dynamics, jumps, correlation breaks)

## Related
- [options-premium-selling.md](options-premium-selling.md)
