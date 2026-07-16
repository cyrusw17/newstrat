# Strategy Research Index

Master catalog of researched strategies, ranked roughly by documented historical edge and institutional relevance. Each entry links to a detailed brief.

---

## Tier A — Exceptional documented returns (institutional / capacity-limited)

| Strategy | Style | Typical returns / Sharpe | Capacity | Detail |
|----------|-------|--------------------------|----------|--------|
| Statistical arbitrage / HFT signal stack (Medallion-style) | Quant HF | ~39% net CAGR (Medallion 1988–2018); Sharpe often 3–10+ at HFT | Very low | [medallion-stat-arb.md](hedge-funds/medallion-stat-arb.md) |
| Multi-strategy platform (pod model) | Multi-manager HF | Mid-teens with low vol (Citadel/Millennium/Point72) | High | [multi-strategy-platforms.md](hedge-funds/multi-strategy-platforms.md) |
| Global macro (Pure Alpha-style) | Discretionary/systematic macro | Highly variable; Bridgewater Pure Alpha +34% in 2025 | Medium–high | [global-macro.md](hedge-funds/global-macro.md) |

## Tier B — Strong long-term academic / practitioner evidence

| Strategy | Style | Typical Sharpe / return | Capacity | Detail |
|----------|-------|-------------------------|----------|--------|
| Time-series momentum / CTA trend following | Systematic futures | Portfolio Sharpe ~0.7–1.4 hyp.; industry CTA ~0.4 net | High | [trend-following-cta.md](quantitative/trend-following-cta.md) |
| Cross-sectional factor premia (value, momentum, carry, quality) | Style premia | Sharpe ~0.5–0.7 per factor; ~1.0+ combined | High | [factor-premia.md](quantitative/factor-premia.md) |
| Equity statistical arbitrage / pairs | Market-neutral quant | Sharpe ~1.0–3.0 (gross, before crowding) | Medium | [statistical-arbitrage.md](quantitative/statistical-arbitrage.md) |
| Long/short equity (momentum + valuation) | Hedge fund classic | PTJ ~19.5% CAGR, multi-decade | Medium | [long-short-equity.md](hedge-funds/long-short-equity.md) |

## Tier C — Day trading / intraday edges (skill- and cost-sensitive)

| Strategy | Style | Typical expectancy | Detail |
|----------|-------|--------------------|--------|
| VWAP bounce / reclaim / fade | Intraday institutional flow | ~55–65% WR with confluence; lower without | [vwap-strategies.md](day-trading/vwap-strategies.md) |
| Opening Range Breakout (ORB) | Intraday momentum | Raw ~45–55% WR; filtered ~55–60% | [opening-range-breakout.md](day-trading/opening-range-breakout.md) |
| Momentum scalping (EMA + volume) | Ultra-short momentum | 55–70% WR at 1:1–1.5 R:R (realistic) | [momentum-scalping.md](day-trading/momentum-scalping.md) |
| VWAP + volatility-band systematic | Intraday systematic | Example Q1-2025 SPY: +8.6%, Sharpe 2.8 (short sample) | [intraday-systematic.md](day-trading/intraday-systematic.md) |

## Tier D — Income / alternative carry strategies

| Strategy | Style | Edge source | Detail |
|----------|-------|-------------|--------|
| Merger / risk arbitrage | Event-driven | Deal-spread premium for break risk | [merger-arbitrage.md](hedge-funds/merger-arbitrage.md) |
| Options premium selling (iron condor, wheel) | Volatility / theta | IV > realized; time decay | [options-premium-selling.md](options-alternatives/options-premium-selling.md) |
| Crypto funding-rate / basis arbitrage | Market-neutral crypto | Perp funding & basis carry | [crypto-funding-arbitrage.md](options-alternatives/crypto-funding-arbitrage.md) |
| Volatility arbitrage | Relative value vol | Implied vs realized vol gap | [volatility-arbitrage.md](options-alternatives/volatility-arbitrage.md) |

## How to use this library

1. Start with [`PERFORMANCE_COMPARISON.md`](PERFORMANCE_COMPARISON.md) for return/risk context.
2. Read the category brief for mechanics, edge, risks, and known practitioners.
3. Use [`data/strategies_catalog.json`](../data/strategies_catalog.json) for programmatic filtering.
4. Verify claims against [`references/SOURCES.md`](references/SOURCES.md).

## Important caveats

- **Survivorship bias:** Failed funds and dead strategies are under-reported.
- **Capacity:** Highest Sharpe strategies often cannot scale (Medallion closed since 1993).
- **Costs:** Day-trading edges die under commissions, spreads, and slippage.
- **Regime dependence:** Mean reversion and trend following fail in opposite regimes.
- **Fees:** Hedge fund net returns can be half of gross (e.g., Medallion 5-and-44).
