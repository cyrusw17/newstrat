# Cross-Strategy Performance Comparison

Compiled research snapshot (as of mid-2026). Figures are approximate, drawn from published academic papers, fund reports, and practitioner backtests. **Not directly comparable** across horizons, leverage, or fee structures.

---

## 1. Headline track records (institutional)

| Strategy / Fund | Period | Gross / Net | Notes |
|-----------------|--------|-------------|-------|
| Renaissance **Medallion** | 1988–2018 | ~66% / ~39% CAGR | Closed to outsiders; nearly no losing years; beta ~0 |
| Paul Tudor Jones (flagship) | ~1980s–2014 | ~19.5% net CAGR | Reportedly no losing years over ~25 years |
| Turtle Traders (Dennis system) | Mid-1980s | Collective >$100M over ~4 years | Classic systematic trend following |
| Bridgewater **Pure Alpha** | 2025 | +34% | Best year in firm history (macro volatility) |
| Point72 | 2025 | +17.5% | Multi-strategy platform |
| D.E. Shaw Composite | 2025 | +18.5% | Multi-strategy / quant |
| AQR Apex | 2025 | +19.6% | Multi-strategy |
| Balyasny | 2025 | +16.7% | Multi-strategy |
| Millennium | 2025 | +10.5% | Large multi-manager |
| Citadel Wellington | 2025 | +10.2% | Flagship multi-strategy |
| S&P 500 (context) | 2025 | +16.4–16.5% | Equity beta benchmark |

Sources: industry press (Reuters, Hedgeweek), Zuckerman / academic Medallion studies, Macro Ops on PTJ.

---

## 2. Risk-adjusted profiles (typical ranges)

| Strategy family | Typical Sharpe | Typical max DD | Holding period | Market beta |
|-----------------|----------------|----------------|----------------|-------------|
| HFT / microstructure | 3.0–10.0+ | Low (if working) | Seconds–minutes | ~0 |
| Equity stat arb | 1.0–3.0 | Moderate (crowding risk) | 1–20 days | ~0 |
| Intraday systematic (filtered) | 1.5–3.0 (short samples) | Low–moderate | Intraday | Low |
| Multi-strategy pods | High consistency, mid-teens return | Controlled by risk limits | Mixed | Low |
| Factor premia (combined) | ~1.0+ | Factor-crash periods | Weeks–months | ~0 (L/S) |
| Trend following (diversified) | 0.7–1.4 (hyp.); ~0.4 industry | Can be large (20–40%+) | Weeks–months | Crisis alpha |
| Single-asset trend | ~0.4 | Large | Weeks–months | Varies |
| CTA industry avg (1987–2015) | ~0.38 | ~16% max DD (sample) | Mixed | Low |
| Merger arb (modern) | Modest absolute; attractive vs vol | Deal-break spikes | Days–months | Low (rises in crashes) |
| Raw day-trading ORB | Modest expectancy | High if undisciplined | Minutes–hours | High |

---

## 3. Factor premia (century evidence, AQR / Ilmanen et al.)

When applied **across asset classes** (long/short):

| Factor | Approx. Sharpe |
|--------|----------------|
| Value | 0.53 |
| Momentum | 0.64 |
| Carry | 0.57 |
| Defensive / Quality | 0.68 |
| Equal-weight multi-factor (US stocks, long sample) | ~1.1 |

Value and momentum are **negatively correlated**, which is why combining them improves portfolio Sharpe.

---

## 4. Day-trading expectancy snapshot

| Setup | Win rate (reported) | Notes |
|-------|---------------------|-------|
| VWAP with full confluence | ~64% | Falls to ~36% without confluence (practitioner data) |
| Raw 15-min ORB | ~46–53% | Filters (RVOL, ATR, HTF bias) lift to ~55–60% |
| ORB retest entries | ~58–65% | Better R-multiples than win rate alone |
| Momentum scalp (realistic) | ~55–70% | Needs ≥1:1.5 R:R or high WR at 1:1 |
| SPY VWAP+σ bands (Q1 2025) | 56% winning days | +8.6% vs SPY −5.0%; Sharpe 2.8 — **short sample** |

---

## 5. What “high returns” usually means

| Goal | More realistic vehicle |
|------|------------------------|
| Extreme absolute CAGR (30%+) | Capacity-limited quant (not investable for most) |
| Mid-teens with low drawdowns | Multi-strategy hedge funds (accredited / institutional) |
| Crisis diversification | CTA / trend following |
| Liquid, scalable alternative premia | Factor + trend portfolios |
| Skill-based absolute returns (retail) | Intraday systems with strict risk — high failure rate |
| Steady income with defined risk | Options premium selling (path-dependent, crash risk) |

---

## 6. Strategy correlation intuition

```
Mean reversion / stat arb  ←→  Trend following / momentum
         (negative correlation — diversify together)

Multi-strat pods           ≈  low equity beta by construction
Merger arb                 ≈  low beta until deal breaks / crises
Options short-vol          ≈  high correlation to “calm” markets; crashes badly
Crypto funding arb         ≈  market-neutral if hedged; venue/operational risk
```

Combining **uncorrelated** edges (trend + mean reversion + event-driven + carry) is the institutional playbook behind multi-strategy platforms.
