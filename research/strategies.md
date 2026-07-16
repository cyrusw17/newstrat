# Deep research: quantitative trading strategies

This note surveys the major families of systematic trading strategies, the
academic evidence behind them, how they are implemented in `newstrat`, and the
practical pitfalls a professional quant must respect. It is meant to be a
living research document — extend it as new strategies are added to
`newstrat/strategies/`.

> **Scope.** All strategies below are implemented as single-instrument,
> daily-frequency, long/flat (optionally long/short) position rules and are
> evaluated by the vectorized backtester in `newstrat/backtest/engine.py`. The
> same *ideas* generalize to cross-sectional (multi-asset), intraday, and
> derivatives contexts, which are noted where relevant.

---

## 1. The three canonical return sources

Most systematic equity/futures strategies harvest one (or a blend) of these
persistent, economically-motivated return sources:

| Source | Economic rationale | Behavioral rationale | Typical horizon |
|--------|--------------------|----------------------|-----------------|
| **Trend / momentum** | Risk transfer, slow diffusion of information | Under-reaction, herding, disposition effect | Weeks–months |
| **Mean reversion / value** | Liquidity provision, risk premia | Over-reaction, sentiment cycles | Days–weeks (stat-arb), years (value) |
| **Carry** | Compensation for bearing risk (funding, roll) | — | Months |

`newstrat` currently implements trend and mean-reversion rules. Carry and
cross-sectional value are natural extensions.

---

## 2. Trend-following / momentum

### 2.1 Moving-average crossover — `SMACrossover`
- **Rule:** long when fast SMA > slow SMA (e.g. 50/200, the "golden cross"),
  else flat/short.
- **Evidence:** trend-following has centuries of out-of-sample evidence
  (Hurst, Ooi & Pedersen, *"A Century of Evidence on Trend-Following
  Investing"*, AQR 2017). The 200-day MA is a widely-cited regime filter.
- **Behavior:** great in persistent bull/bear regimes; bleeds in choppy,
  range-bound markets through whipsaws.
- **Knobs:** `fast`, `slow`, `allow_short`.

### 2.2 Time-series (absolute) momentum — `Momentum`
- **Rule:** long when trailing *N*-day return > 0 (e.g. 6–12 months), else
  flat/short.
- **Evidence:** Moskowitz, Ooi & Pedersen, *"Time Series Momentum"* (JFE 2012)
  document significant TSMOM across 58 instruments and asset classes. Related:
  Jegadeesh & Titman (1993) cross-sectional momentum.
- **Behavior:** similar profile to MA crossover; subject to sharp "momentum
  crashes" at market turning points (Daniel & Moskowitz, 2016).
- **Knobs:** `lookback`, `allow_short`.

### 2.3 MACD signal-line crossover — `MACDTrend`
- **Rule:** long when the MACD line (EMA12 − EMA26) is above its 9-EMA signal.
- **Notes:** a faster, smoothed momentum oscillator; reacts sooner than long
  MAs at the cost of more trades (higher turnover → more cost sensitivity).

### 2.4 Donchian channel breakout — `DonchianBreakout`
- **Rule:** enter long on a break above the rolling *N*-day high; exit on a
  break below the rolling *M*-day low. The core of the famous **Turtle
  Traders** system.
- **Behavior:** captures the fat right tail of big trends; win rate is low
  (many small whipsaw losses) but average win ≫ average loss.
- **Knobs:** `entry`, `exit`.

---

## 3. Mean reversion / contrarian

### 3.1 Z-score / Bollinger reversion — `MeanReversion`
- **Rule:** buy when price is `entry_z` σ below its rolling mean; exit when it
  reverts toward the mean; optionally short the symmetric overbought case.
- **Evidence:** foundation of **pairs trading / statistical arbitrage**
  (Gatev, Goetzmann & Rouwenhorst, 2006). On a single trending instrument it
  tends to lose (you fight the trend) — it shines on stationary spreads.
- **Behavior:** high hit rate, but fat left tail (a reverting position that
  keeps going against you). Position sizing and stop discipline are critical.

### 3.2 RSI contrarian — `RSIReversion`
- **Rule:** buy when RSI < 30 (oversold), exit at RSI ≈ 50, optionally short at
  RSI > 70. Popularized for short-term equity reversion by Larry Connors.
- **Notes:** effective in mean-reverting, high-liquidity indices; dangerous in
  strong trends where RSI can stay "oversold"/"overbought" for a long time.

---

## 4. Benchmark

### 4.1 Buy & hold — `BuyAndHold`
Always fully invested. Any active strategy must be judged **net of costs**
against this benchmark on **risk-adjusted** terms (Sharpe/Calmar), not just raw
return. On a secular equity bull market this is a very hard benchmark to beat
on total return — the value of active rules is usually in *drawdown reduction*.

---

## 5. How `newstrat` evaluates a strategy

The backtester (`newstrat/backtest/engine.py`) is deliberately simple and
transparent:

1. A strategy maps OHLCV → a **target position** in `[-1, 1]`.
2. The position is **lagged one bar** (`shift(1)`) so today's signal is only
   traded tomorrow — this removes look-ahead bias.
3. `strategy_return[t] = position[t-1] * asset_return[t] − cost`, where cost =
   `turnover × cost_bps / 1e4`.
4. Metrics: total return, CAGR, annualized vol, **Sharpe**, **Sortino**,
   **max drawdown**, **Calmar**, win rate, exposure, and trade count
   (`newstrat/backtest/metrics.py`).

### Illustrative result (real SPY, 2005–2024, 1 bp costs)

Run: `python scripts/run_backtest.py --symbol SPY --source auto --start 2005-01-01`

| Strategy | Sharpe | Max DD | Note |
|----------|--------|--------|------|
| Momentum 126d | ~0.75 | ~-23% | Best risk-adjusted; trend capture |
| SMA 50/200 | ~0.73 | ~-34% | Classic golden-cross regime filter |
| Buy & Hold | ~0.61 | ~-55% | High return, brutal GFC drawdown |
| MeanRev z1/20 | ~0.05 | ~-54% | Fights the equity uptrend — poor |

Takeaway consistent with the literature: on a single trending equity index,
**trend/momentum rules improve risk-adjusted returns primarily by cutting
drawdowns**, while naive single-asset mean reversion underperforms.

---

## 6. Pitfalls every quant must respect

- **Look-ahead bias:** never use information not available at decision time.
  (Handled here by lagging positions; be careful when adding features.)
- **Survivorship bias:** backtest on point-in-time universes, not just today's
  survivors.
- **Overfitting / multiple testing:** the more parameter combos you try, the
  more likely you find spurious "alpha". Prefer out-of-sample / walk-forward
  validation and deflated Sharpe ratios (Bailey & López de Prado).
- **Transaction costs & slippage:** high-turnover rules (RSI, MACD, mean
  reversion) are far more cost-sensitive than low-turnover ones (SMA 50/200).
  Always stress `--cost-bps`.
- **Regime dependence:** trend and mean reversion are complementary; a robust
  book usually blends both.
- **Capacity & liquidity:** a rule that works on SPY may be untradeable on a
  microcap.

---

## 7. Research backlog (natural next steps)

- Cross-sectional momentum / value across a stock universe.
- Volatility targeting and risk parity for position sizing.
- Pairs / cointegration-based stat-arb (Engle–Granger, Johansen).
- Walk-forward optimization + parameter-stability heatmaps.
- Carry strategies (futures roll yield, FX carry).
- Kelly / fractional-Kelly and drawdown-constrained sizing.
