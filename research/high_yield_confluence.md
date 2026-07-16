# Deep research: high-yielding quant strategies & confluence

**Question.** Which quant strategies produce the highest *risk-adjusted* yield,
and which ones work well **in confluence** (combined) with each other?

**Short answer.** No single rule reliably wins. The highest, most durable
yields come from **combining low-correlation strategies** and then **scaling the
blend to a target volatility**. In our SPY 2005–2024 study this lifted the
Sharpe ratio from **0.61 (buy & hold)** to **0.87**, while cutting the maximum
drawdown from **−55%** to **−11%**. Diversification across *return sources* — not
any single "holy-grail" strategy — is the real edge.

> Reproduce everything below with:
> ```bash
> python scripts/confluence_analysis.py --symbol SPY --source auto --start 2005-01-01
> ```

---

## 1. What "high-yielding" should mean

Raw total return is a trap: you can always manufacture a big number with enough
leverage, right up until a drawdown wipes you out. Professionals rank strategies
by **risk-adjusted** yield and **survivability**:

- **Sharpe ratio** — excess return per unit of volatility. The primary yardstick.
- **Sortino** — like Sharpe but only penalizes *downside* volatility.
- **Calmar** — CAGR ÷ |max drawdown|. Rewards strategies that avoid deep holes.
- **Max drawdown** — the peak-to-trough loss that actually makes investors (and
  risk desks) capitulate.

A strategy with a 0.9 Sharpe and −12% drawdown is *more* leverable — and
therefore ultimately higher-yielding — than one with a flashy CAGR and a −55%
drawdown, because you can safely apply leverage to the former.

---

## 2. The highest-yielding *return sources* (leverage-adjusted)

Ranked roughly by historical standalone Sharpe available to a systematic trader:

| Rank | Return source | Why it pays | Typical Sharpe¹ | Main risk |
|------|---------------|-------------|-----------------|-----------|
| 1 | **Cross-sectional + time-series momentum / trend** | Under-reaction, risk transfer | 0.5–1.0 | Sharp "momentum crashes" at turns |
| 2 | **Carry** (FX, futures roll, bond term premium) | Paid to bear funding/roll risk | 0.5–0.8 | Correlated blowups in crises |
| 3 | **Short volatility / variance risk premium** | Insurance seller's premium | 0.8–1.2 *until it isn't* | Catastrophic left tail (Feb 2018) |
| 4 | **Statistical arbitrage / pairs** (market-neutral) | Liquidity provision, mispricing | 0.8–1.5 (capacity-limited) | Crowding, regime breaks |
| 5 | **Equity factors** (value, quality, low-vol, size) | Risk premia + behavioral | 0.2–0.5 each | Long droughts (value 2010s) |
| 6 | **Mean reversion** (single asset) | Over-reaction | often < 0.3 standalone | Fights trends; fat left tail |

¹ Indicative long-run, cost-aware ranges from the literature (AQR, Moskowitz et
al. 2012, Gatev et al. 2006, Israelov & Nielsen on vol premia). Numbers vary by
universe, period, and implementation.

**Key nuance:** the *raw* Sharpe of a source matters less than its **correlation
to what you already own**. A mediocre standalone strategy that is negatively
correlated to your book can raise the *portfolio* Sharpe more than a great
strategy that duplicates existing risk.

---

## 3. Why confluence works — the only free lunch

For two strategies with Sharpe-equivalent returns, equal vol σ, and correlation
ρ, an equal-weight blend has volatility:

\[ \sigma_{blend} = \sigma \sqrt{\tfrac{1+\rho}{2}} \]

- ρ = **1.0** → σ unchanged (no benefit; they're the same bet).
- ρ = **0.0** → σ drops by ~29% → Sharpe rises by ~41%.
- ρ = **−0.4** → σ drops by ~45% → Sharpe nearly *doubles*.

Since return adds linearly but risk adds *sub-linearly* when ρ < 1, blending
uncorrelated strategies raises Sharpe "for free." This is why combining
**trend** (works in trending regimes) with **mean reversion** (works in ranging
regimes) is so effective — they are structurally anti-correlated.

---

## 4. Empirical confluence — measured correlations (SPY, 2005–2024)

Pairwise correlation of **daily net strategy returns** (from
`scripts/confluence_analysis.py`):

|                | SMA 50/200 | Momentum | MACD | Donchian | MeanRev | RSI |
|----------------|-----------:|---------:|-----:|---------:|--------:|----:|
| **SMA 50/200** | 1.00 | 0.80 | 0.29 | 0.39 | 0.23 | 0.38 |
| **Momentum**   | 0.80 | 1.00 | 0.34 | 0.50 | 0.00 | 0.13 |
| **MACD**       | 0.29 | 0.34 | 1.00 | 0.52 | −0.29 | 0.10 |
| **Donchian**   | 0.39 | 0.50 | 0.52 | 1.00 | **−0.41** | 0.00 |
| **MeanRev**    | 0.23 | 0.00 | −0.29 | **−0.41** | 1.00 | 0.59 |
| **RSI**        | 0.38 | 0.13 | 0.10 | 0.00 | 0.59 | 1.00 |

Observations:

- **Trend strategies cluster together** — SMA & Momentum are 0.80 correlated;
  stacking both adds little diversification (redundant risk).
- **Mean reversion is the best diversifier** — MeanRev's average correlation to
  peers is just **0.02**, and it is **negatively** correlated with the breakout
  and MACD trend rules (−0.41, −0.29). Despite being a *losing* standalone
  strategy on SPY, it improves the blend.
- **Best confluence pairs** (lowest ρ): Donchian + MeanRev (−0.41),
  MACD + MeanRev (−0.29), Momentum + MeanRev (0.00).

![Correlation heatmap](../out/confluence_correlation.png)
*(regenerate with the command above; also saved to `out/confluence_correlation.png`)*

---

## 5. Which combinations actually yielded the most

Performance of base vs. **combined** strategies, sorted by Sharpe (SPY 2005–2024,
1 bp costs, vol-target overlay allowed up to 3× leverage):

| Strategy | CAGR | Ann Vol | **Sharpe** | Max DD | **Calmar** |
|----------|-----:|--------:|-----------:|-------:|-----------:|
| **Vol-target ensemble @15%** | 6.0% | 7.1% | **0.87** | **−10.6%** | **0.57** |
| **Ensemble (trend only)** | 7.4% | 8.8% | 0.85 | −15.2% | 0.48 |
| **Ensemble (all 6)** / Majority vote | 5.5% | 7.3% | 0.78 | −18.9% | 0.29 |
| Momentum 126d (best single) | 8.3% | 11.6% | 0.75 | −23.4% | 0.36 |
| SMA 50/200 (best single) | 9.2% | 13.3% | 0.73 | −33.7% | 0.27 |
| Regime switch (mom/rsi) | 8.7% | 14.7% | 0.64 | −33.7% | 0.26 |
| **Buy & Hold** | 10.3% | 19.0% | 0.61 | **−55.2%** | 0.19 |
| Confluence gate (≥4/6) | 2.6% | 4.4% | 0.60 | −10.9% | 0.23 |
| MeanRev (worst single) | −0.7% | 17.3% | 0.05 | −53.6% | −0.01 |

![Combined equity curves](../out/confluence_equity.png)

### What the results say

1. **Blending beats picking.** The equal-weight ensembles (Sharpe 0.78–0.85)
   beat *every* individual component's Sharpe and roughly **halved** the
   drawdown vs. buy & hold. This is the diversification math of §3 in action.
2. **Trend-only ensemble ≈ all-six ensemble on return, but** the all-six blend
   has lower vol and drawdown because mean reversion, though a poor standalone,
   is a superb diversifier (§4).
3. **Volatility targeting is the highest-yielding overlay.** Scaling the
   ensemble to a constant 15% vol (levering the calm periods, de-risking the
   turbulent ones) produced the **best Sharpe (0.87) and Calmar (0.57)** with a
   −10.6% max drawdown. This is exactly how managed-futures / risk-premia funds
   manufacture "high yield" from modest raw signals. Caveat: it is
   high-turnover (daily re-leveraging), so it is the most **cost- and
   slippage-sensitive** — stress it with `--cost-bps`.
4. **Confluence gating trades conviction for safety.** Requiring ≥4 of 6
   strategies to agree gave the smallest drawdown of the active rules (−10.9%)
   but left a lot of return on the table (it sits in cash most of the time,
   exposure ≈ 20%). Good for capital preservation, not for maximum yield.
5. **Regime switching underwhelmed here** because it is "all-or-nothing" (100%
   trend or 100% mean reversion). Smoothly *blending* the two (the ensemble)
   diversified better than hard-switching between them.

---

## 6. A practical high-yield confluence recipe

Synthesizing the evidence, a robust, high-yielding systematic book looks like:

1. **Collect diverse return sources**, not variations of one. At minimum: a
   trend/momentum sleeve **and** a mean-reversion / carry sleeve.
2. **Weight by risk, not by dollars.** Equal-risk (inverse-vol / risk-parity)
   weighting stops the highest-vol strategy from dominating. (Implemented here
   as the equal-weight ensemble on already-normalized `[-1,1]` signals; a
   true inverse-vol weighting is the natural next step.)
3. **Target portfolio volatility** (e.g. 10–15%), levering up in calm markets
   and cutting risk in storms. This is the single biggest Sharpe/Calmar lever.
4. **Respect costs and capacity.** Prefer lower-turnover members; always
   backtest net of realistic transaction costs and slippage.
5. **Cap leverage and add drawdown controls.** High yield is only real if you
   survive the tail. Fractional-Kelly sizing and a drawdown "circuit breaker"
   belong in production.

### Mapping to `newstrat`

| Concept | Where it lives |
|---------|----------------|
| Blend / risk weighting | `EnsembleAverage` |
| Agreement / conviction | `MajorityVote`, `ConfluenceGate` |
| Regime adaptivity | `RegimeSwitch` |
| Volatility targeting + leverage | `VolatilityTarget` + `Backtester(max_leverage=...)` |
| Correlation & performance study | `scripts/confluence_analysis.py` |

---

## 7. Caveats

- Single-instrument daily study on **one index over one 20-year path**;
  correlations and rankings shift across assets, periods, and frequencies.
- No slippage/borrow/financing costs beyond a flat per-turnover bp charge;
  the vol-target result in particular would erode under realistic costs.
- Vol targeting assumes you can lever — real leverage has funding cost, margin
  calls, and gap risk.
- Parameters here are conventional defaults, **not** optimized; that is
  deliberate, to avoid overfitting. Use walk-forward validation before trusting
  any tuned variant.

**Bottom line:** chase *diversified, risk-managed confluence*, not a single
magic strategy. Combine anti-correlated sleeves (trend + mean reversion),
weight by risk, and target volatility — that is where durable high yield comes
from.
