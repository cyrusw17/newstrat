# Momentum Scalping

## Overview

Ultra-short holding (seconds to minutes) that captures continuation after a momentum impulse — often on high-relative-volume stocks, index futures, or liquid FX. Edge comes from **order-flow continuation** and short-horizon trend persistence, not from predicting multi-day moves.

## Typical toolkit (keep lean)
- VWAP (bias)
- Fast EMAs (9 / 21 common)
- Short RSI (5–9) for exhaustion, not primary entry
- Raw volume / relative volume
- Optional: Level 2 / time & sales for order-flow scalps

## Primary setups

### EMA pullback in trend
- 9 EMA above 21 EMA (long bias); price pulls to 9 (or 21 in strong trends).
- Enter on first reclaim / bounce candle; stop under pullback low.
- Target prior swing or 1.5–2R.

### VWAP reclaim / bounce scalp
- Same logic as VWAP day-trading but smaller targets (ticks / points).

### Breakout reclaim
- Failed breakout, then reclaim of broken level — short-covering / FOMO fuel.

### Relative strength / weakness
- Stock diverges from index; scalp the stronger (long) or weaker (short) name.

## Win-rate math (critical)
| Risk:Reward | Approx. WR needed (after costs) |
|-------------|----------------------------------|
| 1:1 | ~55–60% |
| 1:1.5 | ~45%+ |
| 1:2 | ~40%+ |

Realistic sustained scalp WR often cited in **55–70%** range. Claims of 80%+ are usually selection-biased.

## Stock selection heuristics (equities)
- Smaller float / high RVOL names for larger moves (also higher risk)
- Avoid low-liquidity names (slippage kills edge)
- Prefer first 1–2 hours of session

## Risks
- Commission / spread / slippage dominate P&L
- Overtrading; revenge trading after streaks
- Gap risk if holding through news (scalpers should flat into events)
- Pattern day trader / capital rules (US equities)

## Related
- [vwap-strategies.md](vwap-strategies.md)
- [opening-range-breakout.md](opening-range-breakout.md)
