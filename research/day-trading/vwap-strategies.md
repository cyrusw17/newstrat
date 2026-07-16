# VWAP Day-Trading Strategies

## Overview

**Volume-Weighted Average Price (VWAP)** is the session’s average price weighted by volume. Institutions use it as a benchmark for execution quality. Day traders treat VWAP as a **dynamic fair-value line** and a proxy for institutional inventory bias — not as a standalone buy/sell signal.

## Core setups

### 1. VWAP Bounce (trend continuation)
- **Condition:** Strong morning trend; price holds above (long) or below (short) VWAP.
- **Entry:** Pullback tags VWAP with rejection (wick, declining pullback volume, reclaim of short EMA).
- **Stop:** Beyond pullback extreme / VWAP flush.
- **Edge:** Institutions that missed the open often add toward VWAP.

### 2. VWAP Reclaim
- **Condition:** Flush through VWAP, then decisive close back through it.
- **Entry:** Reclaim confirmation candle + volume.
- **Stop:** Flush low/high.
- **Edge:** Sentiment flip; trapped shorts/longs fuel continuation.

### 3. VWAP Fade (mean reversion)
- **Condition:** Range day or weak trend; price stretched from VWAP / outer σ bands.
- **Entry:** Rejection at 2σ VWAP band or failed break.
- **Stop:** Beyond band extreme.
- **Edge:** Mean reversion when no institutional trend conviction.

### 4. Failed reclaim (trap)
- Trade the failure of a reclaim attempt when higher-timeframe structure disagrees.

## Performance evidence

| Source / claim | Metric | Caveat |
|----------------|--------|--------|
| Practitioner VWAP confluence trades | ~64% win rate when daily trend + morning structure align; ~36% when they don’t | Single-trader sample; selection bias |
| CapMint scalping survey | VWAP mean reversion R:R often 1.5–3:1; hold 2–10 min | Educational ranges |
| Futures VWAP bounce (ES/NQ guides) | Multiple entries on trend days; stop 5–10 ES pts beyond VWAP | Needs trending session |

## Best windows
- Strongest: ~9:45–11:30 AM ET
- Weakest: midday chop; repeated VWAP crosses = no edge

## Confluence checklist
1. Daily / higher-timeframe bias
2. Morning trend structure
3. Volume confirmation at VWAP
4. Alignment with 9/20 EMA or key levels
5. Defined structural stop (not “VWAP ± N ticks” alone)

## Risks
- Blind VWAP trading in chop
- Fighting strong trend relative to VWAP
- Overtrading midday
- Ignoring costs on thin names

## Related
- [momentum-scalping.md](momentum-scalping.md)
- [intraday-systematic.md](intraday-systematic.md)
