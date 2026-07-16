# Opening Range Breakout (ORB)

## Overview

ORB trades a break of the high/low established in the first N minutes of the regular session (commonly 5, 15, or 30 minutes). Popularized by **Toby Crabel** in the early 1990s; still widely used in equities, index futures, and FX.

## Mechanics

1. Mark opening-range high and low after the chosen window.
2. Enter long on break/close above the high (short below the low).
3. Stop typically at opposite side of range or midpoint / ATR-based.
4. Targets: 1.5–2R, prior day levels, or trail.

## Variants that improve expectancy

| Filter | Rationale | Reported effect |
|--------|-----------|-----------------|
| Relative volume (e.g. RVOL ≥ 1.5×) | Confirms institutional participation | Fewer false breaks; WR lift toward ~58% in some studies |
| ATR / volatility sizing | Normalizes risk across gap days | Improves profit factor (e.g. ~1.2 → ~1.8 claimed with dual filters) |
| Higher-timeframe trend bias | Avoids counter-trend traps | Skips weakest setups |
| Retest entry | Wait for break then pullback to OR level | ~58–65% WR on filtered retests; tighter stops |
| Gap filter | Gap ≥ ~1% large-cap / ~3% mid-cap | Opening auction has a “story” |

## Backtest snapshot (public research)

| Study / source | Sample | Result |
|----------------|--------|--------|
| Unfiltered 15-min ORB (S&P names) | Decade-scale | WR ~46% |
| Dual filter RVOL + ATR | ~5,000 sessions | WR ~58%; PF ~1.8 |
| Large multi-symbol ORB scan | 190k+ trades | Avg WR ~52–53%; top symbols much higher |
| GrandAlgo practitioner summary | Multi-asset | Raw WR 45–55%; avg winner ~1.3–1.8R when targeting 2R |

## Timeframe notes
- **5-min:** More signals, more noise.
- **15-min:** Common balance of frequency and quality.
- **30-min:** Slightly higher average WR; fewer trades; misses some trend-day early move.

## When ORB fails
- Flat open, no gap, low volume
- Contested range (many crosses inside OR window)
- Midday extension without fresh volume
- Stop-hunting environments in HFT-dominated names

## Risk rules that matter more than entry
- Cap risk per trade (e.g. 0.25–1% of equity)
- Skip if OR width > ATR threshold (range already too wide)
- One attempt per direction per day
- Prefer liquid large-caps / index futures

## Related
- [vwap-strategies.md](vwap-strategies.md)
- [momentum-scalping.md](momentum-scalping.md)
