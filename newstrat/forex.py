"""Forex research helpers: data, a strategy pool, and an adaptive selector.

This ties the toolkit together for FX walk-forward research on OANDA:

* :data:`MAJOR_PAIRS` - default liquid FX universe (Yahoo symbols).
* :func:`fx_strategy_pool` - a diverse pool of long/short trend & mean-reversion
  candidates tuned for daily FX.
* :func:`make_confluence_selector` - returns a ``select_fn`` for
  :class:`newstrat.backtest.WalkForward` that, on each training window, keeps
  the candidates that were robust in-sample and blends them into a
  volatility-targeted, inverse-vol-weighted **confluence** ensemble (directly
  applying the diversification findings in ``research/high_yield_confluence.md``).
"""
from __future__ import annotations

from typing import Callable, Sequence

import numpy as np
import pandas as pd

from newstrat.backtest.engine import Backtester
from newstrat.data import load_prices
from newstrat.strategies import (
    Strategy,
    SMACrossover,
    Momentum,
    MACDTrend,
    DonchianBreakout,
    MeanReversion,
    RSIReversion,
    EnsembleAverage,
    RegimeSwitch,
    TrendFilter,
    EfficiencyGate,
    VolatilityTarget,
    RiskSizer,
    Flat,
)


def _size(core, sizing, target_vol, max_leverage, risk_per_trade, atr_mult, label):
    """Wrap a core strategy in the chosen position sizer."""
    if sizing == "risk":
        return RiskSizer(core, risk_per_trade=risk_per_trade, atr_mult=atr_mult,
                         max_leverage=max_leverage, name=f"Risk-{label}@{risk_per_trade:.0%}")
    return VolatilityTarget(core, target_vol=target_vol, max_leverage=max_leverage,
                            name=f"VT-{label}@{target_vol:.0%}")

#: Default liquid FX universe (Yahoo Finance symbols).
MAJOR_PAIRS = [
    "EURUSD=X", "GBPUSD=X", "USDJPY=X", "AUDUSD=X",
    "USDCHF=X", "USDCAD=X", "NZDUSD=X",
]

#: Majors + two liquid non-USD crosses (EUR/GBP, EUR/JPY). These crosses
#: diversify away from a single USD regime, which materially smooths the
#: portfolio and lifts the Sharpe (USD trends in 2017/2022 hurt all USD-pair
#: mean reversion at once). This is the recommended walk-forward universe.
#: GBP/JPY is intentionally excluded from the default set: it is far more
#: volatile and hurt consistency in testing (add it via ``--pairs`` if desired).
EXTENDED_PAIRS = MAJOR_PAIRS + ["EURGBP=X", "EURJPY=X"]

#: Everything, including the volatile GBP/JPY cross.
ALL_PAIRS = MAJOR_PAIRS + ["EURGBP=X", "EURJPY=X", "GBPJPY=X"]

#: Liquid commodity futures (Yahoo symbols). Trade on a ~252-day calendar.
COMMODITIES = ["GC=F", "SI=F", "CL=F", "HG=F", "NG=F"]

#: Liquid crypto (Yahoo symbols). Trade 365 days/year.
CRYPTO = ["BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "LTC-USD"]

#: Per-asset-class metadata: instruments, annualization, cost model, and the
#: style that matches the asset class (FX mean-reverts; crypto/commodities
#: trend). ``mode`` is the recommended default selector for that class.
ASSET_CLASSES = {
    "fx":          {"pairs": EXTENDED_PAIRS, "periods_per_year": 252, "cost": "oanda_fx", "mode": "meanrev_gated"},
    "fx_majors":   {"pairs": MAJOR_PAIRS,    "periods_per_year": 252, "cost": "oanda_fx", "mode": "meanrev_gated"},
    "commodities": {"pairs": COMMODITIES,    "periods_per_year": 252, "cost": "cfd",      "mode": "trend_gated"},
    "crypto":      {"pairs": CRYPTO,         "periods_per_year": 365, "cost": "cfd",      "mode": "trend_gated"},
}


def load_fx(pair: str, start: str, end: str | None = None, source: str = "auto") -> pd.DataFrame:
    """Load daily OHLCV for an FX pair (thin wrapper over :func:`load_prices`)."""
    return load_prices(pair, start=start, end=end, source=source)


def default_universe() -> list[str]:
    """Recommended FX universe for the walk-forward (majors + EUR/GBP, EUR/JPY)."""
    return list(EXTENDED_PAIRS)


def fx_strategy_pool() -> list[Strategy]:
    """A diverse pool of long/short FX candidates (trend + mean reversion).

    FX majors exhibit both short-horizon mean reversion and medium-horizon
    trend/carry, so the pool spans both styles at several speeds. All members
    allow shorts (you can freely short FX).
    """
    pool: list[Strategy] = []

    # --- Mean reversion (FX reverts intraday/daily) ---
    for w, z in [(10, 1.0), (15, 1.5), (20, 1.0), (20, 2.0)]:
        pool.append(MeanReversion(window=w, entry_z=z, exit_z=0.0, allow_short=True))
    # Connors-style short-RSI reversion + classic RSI.
    pool.append(RSIReversion(window=2, lower=10, upper=90, exit_level=50, allow_short=True))
    pool.append(RSIReversion(window=3, lower=15, upper=85, exit_level=50, allow_short=True))
    pool.append(RSIReversion(window=14, lower=30, upper=70, exit_level=50, allow_short=True))

    # --- Trend / momentum (carry & trend) ---
    for lb in [20, 60, 120]:
        pool.append(Momentum(lookback=lb, allow_short=True))
    for f, s in [(10, 40), (20, 80), (50, 200)]:
        pool.append(SMACrossover(fast=f, slow=s, allow_short=True))
    pool.append(MACDTrend(allow_short=True))
    pool.append(DonchianBreakout(entry=20, exit=10))
    pool.append(DonchianBreakout(entry=55, exit=20))

    return pool


def _trend_pool() -> list[Strategy]:
    pool: list[Strategy] = []
    for lb in [20, 60, 120]:
        pool.append(Momentum(lookback=lb, allow_short=True))
    for f, s in [(10, 40), (20, 80), (50, 200)]:
        pool.append(SMACrossover(fast=f, slow=s, allow_short=True))
    pool.append(MACDTrend(allow_short=True))
    pool.append(DonchianBreakout(entry=20, exit=10))
    pool.append(DonchianBreakout(entry=55, exit=20))
    return pool


def _mean_reversion_pool() -> list[Strategy]:
    pool: list[Strategy] = []
    for w, z in [(10, 1.0), (15, 1.5), (20, 1.0), (20, 2.0)]:
        pool.append(MeanReversion(window=w, entry_z=z, exit_z=0.0, allow_short=True))
    pool.append(RSIReversion(window=2, lower=10, upper=90, exit_level=50, allow_short=True))
    pool.append(RSIReversion(window=3, lower=15, upper=85, exit_level=50, allow_short=True))
    pool.append(RSIReversion(window=14, lower=30, upper=70, exit_level=50, allow_short=True))
    return pool


def _inv_vol_blend(scored, name):
    """scored: list of (sharpe, vol, strategy). Returns an inverse-vol EnsembleAverage."""
    if not scored:
        return None
    inv_vol = np.array([1.0 / v for (_, v, _) in scored])
    weights = inv_vol / inv_vol.sum()
    members = [st for (_, _, st) in scored]
    return EnsembleAverage(members, weights=weights, name=name)


def _score_pool(pool, backtester, train):
    scored = []
    for strat in pool:
        try:
            res = backtester.run(strat, train)
        except Exception:
            continue
        sharpe = res.metrics.get("sharpe", float("nan"))
        vol = res.metrics.get("ann_vol", float("nan"))
        if np.isfinite(sharpe) and np.isfinite(vol) and vol > 1e-6:
            scored.append((sharpe, vol, strat))
    return scored


def make_style_balanced_selector(
    backtester: Backtester,
    target_vol: float = 0.08,
    max_leverage: float = 2.0,
    style_weighting: str = "equal",   # "equal" | "sharpe"
    drop_negative: bool = True,
    styles: Sequence[str] = ("trend", "meanrev"),
) -> Callable[[pd.DataFrame], Strategy]:
    """Confluence selector that blends a *trend* sleeve and a *mean-reversion*
    sleeve, then volatility-targets the combination.

    This applies the core research finding: combine complementary, low-
    correlation styles rather than picking the single best in-sample strategy.
    Within each sleeve, members are inverse-vol weighted (risk parity). The two
    sleeves are combined either equally (``style_weighting="equal"``) or in
    proportion to their in-sample Sharpe (``"sharpe"``), giving a little
    adaptivity without the overfitting of hard top-K selection.
    """

    style_map = {"trend": _trend_pool, "meanrev": _mean_reversion_pool}

    def select_fn(train: pd.DataFrame) -> Strategy:
        sleeves = []
        sleeve_scores = []
        for label in styles:
            pool_fn = style_map[label]
            scored = _score_pool(pool_fn(), backtester, train)
            if drop_negative:
                pos = [t for t in scored if t[0] > 0]
                scored = pos or scored  # if all negative, keep all (still diversify)
            blend = _inv_vol_blend(scored, name=f"{label}-blend")
            if blend is not None:
                sleeves.append(blend)
                sleeve_scores.append(max(0.0, float(np.mean([s for (s, _, _) in scored]))))

        if not sleeves:
            return Flat(name="Flat (no edge)")

        if style_weighting == "pick":
            # Winner-take-all: use only the style that fit this instrument's
            # recent regime best in-sample (coarse, robust regime adaptation).
            best = int(np.argmax(sleeve_scores)) if sleeve_scores else 0
            sleeves = [sleeves[best]]
            w = np.array([1.0])
        elif style_weighting == "sharpe" and sum(sleeve_scores) > 1e-9:
            w = np.array(sleeve_scores) / sum(sleeve_scores)
        else:
            w = np.array([1.0 / len(sleeves)] * len(sleeves))

        combo = EnsembleAverage(sleeves, weights=w, name=f"Confluence[{len(sleeves)} styles]")
        return VolatilityTarget(
            combo, target_vol=target_vol, max_leverage=max_leverage,
            name=f"VT-StyleConfluence@{target_vol:.0%}",
        )

    return select_fn


def make_regime_selector(
    backtester: Backtester,
    target_vol: float = 0.08,
    max_leverage: float = 2.0,
    ma_window: int = 100,
    slope_window: int = 20,
    drop_negative: bool = True,
) -> Callable[[pd.DataFrame], Strategy]:
    """Indicator-driven regime confluence: **trend when trending, mean-revert
    when ranging** (regime judged by a long MA's level + slope, both
    directions).

    Each style is an inverse-vol blend of its in-sample-positive members, so we
    still diversify *within* a style, but the trend-vs-mean-reversion choice is
    made per-bar by a robust price indicator rather than by overfit in-sample
    Sharpe. The whole thing is volatility-targeted.
    """

    def select_fn(train: pd.DataFrame) -> Strategy:
        trend_scored = _score_pool(_trend_pool(), backtester, train)
        mr_scored = _score_pool(_mean_reversion_pool(), backtester, train)
        if drop_negative:
            trend_scored = [t for t in trend_scored if t[0] > 0] or trend_scored
            mr_scored = [t for t in mr_scored if t[0] > 0] or mr_scored

        trend_blend = _inv_vol_blend(trend_scored, name="trend-blend")
        mr_blend = _inv_vol_blend(mr_scored, name="meanrev-blend")
        if trend_blend is None and mr_blend is None:
            return Flat(name="Flat (no edge)")
        if trend_blend is None:
            core: Strategy = mr_blend
        elif mr_blend is None:
            core = trend_blend
        else:
            core = RegimeSwitch(
                trend=trend_blend,
                mean_reversion=mr_blend,
                ma_window=ma_window,
                slope_window=slope_window,
                both_directions=True,
                name="Regime[trend|meanrev]",
            )
        return VolatilityTarget(
            core, target_vol=target_vol, max_leverage=max_leverage,
            name=f"VT-Regime@{target_vol:.0%}",
        )

    return select_fn


def make_trendfiltered_meanrev_selector(
    backtester: Backtester,
    target_vol: float = 0.08,
    max_leverage: float = 2.0,
    tf_window: int = 100,
    band: float = 0.0,
    follow_trend: float = 0.0,
    drop_negative: bool = True,
) -> Callable[[pd.DataFrame], Strategy]:
    """Trend-filtered mean reversion — the FX workhorse.

    Blend the in-sample-positive mean-reversion members (inverse-vol), wrap the
    blend in a :class:`TrendFilter` so we never fade a runaway trend, then
    volatility-target. Mean reversion is the persistent FX edge; the trend
    filter removes its single worst failure mode.
    """

    def select_fn(train: pd.DataFrame) -> Strategy:
        scored = _score_pool(_mean_reversion_pool(), backtester, train)
        if drop_negative:
            scored = [t for t in scored if t[0] > 0] or scored
        blend = _inv_vol_blend(scored, name="meanrev-blend")
        if blend is None:
            return Flat(name="Flat (no edge)")
        filtered = TrendFilter(
            blend, window=tf_window, band=band, follow_trend=follow_trend, name="TF-meanrev",
        )
        return VolatilityTarget(
            filtered, target_vol=target_vol, max_leverage=max_leverage,
            name=f"VT-TFMeanRev@{target_vol:.0%}",
        )

    return select_fn


def make_ranging_meanrev_selector(
    backtester: Backtester,
    target_vol: float = 0.08,
    max_leverage: float = 2.0,
    er_window: int = 20,
    er_max: float = 0.35,
    trend_scale: float = 0.0,
    drop_negative: bool = True,
) -> Callable[[pd.DataFrame], Strategy]:
    """Mean reversion that only trades in *ranging* regimes.

    Blend the in-sample-positive mean-reversion members (inverse-vol), gate the
    blend with an :class:`EfficiencyGate` so it stands aside during clean trends
    (Kaufman ER high), then volatility-target. This targets the persistent FX
    edge (fade noise in ranges) while sidestepping trend-fighting losses.
    """

    def select_fn(train: pd.DataFrame) -> Strategy:
        scored = _score_pool(_mean_reversion_pool(), backtester, train)
        if drop_negative:
            scored = [t for t in scored if t[0] > 0] or scored
        blend = _inv_vol_blend(scored, name="meanrev-blend")
        if blend is None:
            return Flat(name="Flat (no edge)")
        gated = EfficiencyGate(
            blend, window=er_window, threshold=er_max, regime="range",
            off_scale=trend_scale, name="ER-meanrev",
        )
        return VolatilityTarget(
            gated, target_vol=target_vol, max_leverage=max_leverage,
            name=f"VT-RangeMeanRev@{target_vol:.0%}",
        )

    return select_fn


def make_dual_regime_selector(
    backtester: Backtester,
    target_vol: float = 0.08,
    max_leverage: float = 2.0,
    er_window: int = 20,
    er_threshold: float = 0.35,
    drop_negative: bool = True,
) -> Callable[[pd.DataFrame], Strategy]:
    """Two regime-gated sleeves summed together — the strongest FX confluence.

    * **Trend sleeve** (inverse-vol blend of trend members) trades *only when
      the market is trending* (Kaufman ER >= ``er_threshold``).
    * **Mean-reversion sleeve** trades *only when the market is ranging*
      (ER < ``er_threshold``).

    Because the two sleeves are active in mutually-exclusive regimes, summing
    them lets each capture the environment it is good at (trend rides USD/JPY;
    mean reversion fades EUR/GBP ranges) without diluting one another. The sum
    is volatility-targeted for a stable risk profile.
    """

    def _blend(pool_fn):
        scored = _score_pool(pool_fn(), backtester, train_ref["train"])
        if drop_negative:
            scored = [t for t in scored if t[0] > 0] or scored
        return _inv_vol_blend(scored, name="blend")

    train_ref = {"train": None}

    def select_fn(train: pd.DataFrame) -> Strategy:
        train_ref["train"] = train
        trend_blend = _blend(_trend_pool)
        mr_blend = _blend(_mean_reversion_pool)
        sleeves = []
        if trend_blend is not None:
            sleeves.append(EfficiencyGate(
                trend_blend, window=er_window, threshold=er_threshold,
                regime="trend", name="trend@trend-regime",
            ))
        if mr_blend is not None:
            sleeves.append(EfficiencyGate(
                mr_blend, window=er_window, threshold=er_threshold,
                regime="range", name="meanrev@range-regime",
            ))
        if not sleeves:
            return Flat(name="Flat (no edge)")

        combo = EnsembleAverage(sleeves, weights=[1.0] * len(sleeves), name="DualRegimeConfluence")
        return VolatilityTarget(
            combo, target_vol=target_vol, max_leverage=max_leverage,
            name=f"VT-DualRegime@{target_vol:.0%}",
        )

    return select_fn


def make_meanrev_selector(
    backtester: Backtester,
    target_vol: float = 0.08,
    max_leverage: float = 2.0,
    min_is_sharpe: float = 0.0,
    er_window: int = 20,
    er_max: float | None = None,
    top_k: int = 4,
    sizing: str = "vol",
    risk_per_trade: float = 0.02,
    atr_mult: float = 2.0,
) -> Callable[[pd.DataFrame], Strategy]:
    """Pure mean-reversion confluence with a per-window in-sample edge gate.

    On each training window it inverse-vol blends the best ``top_k``
    mean-reversion members. **If the strongest member's in-sample Sharpe is
    below ``min_is_sharpe`` it goes flat** for that pair-window — i.e. it only
    trades a pair while mean reversion is actually working there, sitting out
    when the pair is trending (e.g. USD/JPY during its multi-year run). This is
    the risk-management step that turns a break-even basket profitable.

    Optionally restrict trading to ranging bars via ``er_max`` (Kaufman ER).
    """

    def select_fn(train: pd.DataFrame) -> Strategy:
        scored = _score_pool(_mean_reversion_pool(), backtester, train)
        scored.sort(key=lambda x: x[0], reverse=True)
        if not scored or scored[0][0] < min_is_sharpe:
            return Flat(name="Flat (no in-sample MR edge)")
        chosen = [t for t in scored if t[0] > 0][:top_k] or scored[:1]
        blend = _inv_vol_blend(chosen, name="meanrev-blend")
        core: Strategy = blend
        if er_max is not None:
            core = EfficiencyGate(
                blend, window=er_window, threshold=er_max, regime="range", name="ER-meanrev",
            )
        return _size(core, sizing, target_vol, max_leverage, risk_per_trade, atr_mult, "MeanRev")

    return select_fn


def make_trend_selector(
    backtester: Backtester,
    target_vol: float = 0.10,
    max_leverage: float = 3.0,
    min_is_sharpe: float = 0.3,
    top_k: int = 4,
    sizing: str = "vol",
    risk_per_trade: float = 0.02,
    atr_mult: float = 2.0,
) -> Callable[[pd.DataFrame], Strategy]:
    """Trend-following counterpart of :func:`make_meanrev_selector`.

    Blends the best in-sample **trend** members (inverse-vol) with the same
    per-window sit-out gate, then volatility-targets. This is the right style
    for trending asset classes (crypto, many commodities), where fading moves
    (mean reversion) is a losing game.
    """

    def select_fn(train: pd.DataFrame) -> Strategy:
        scored = _score_pool(_trend_pool(), backtester, train)
        scored.sort(key=lambda x: x[0], reverse=True)
        if not scored or scored[0][0] < min_is_sharpe:
            return Flat(name="Flat (no in-sample trend edge)")
        chosen = [t for t in scored if t[0] > 0][:top_k] or scored[:1]
        blend = _inv_vol_blend(chosen, name="trend-blend")
        return _size(blend, sizing, target_vol, max_leverage, risk_per_trade, atr_mult, "Trend")

    return select_fn


def make_adaptive_selector(
    backtester: Backtester,
    target_vol: float = 0.10,
    max_leverage: float = 3.0,
    min_is_sharpe: float = 0.3,
    top_k: int = 4,
) -> Callable[[pd.DataFrame], Strategy]:
    """Asset-class-agnostic adaptive confluence selector.

    For each training window it scores **both** a trend pool and a
    mean-reversion pool, then allocates to whichever style(s) actually have an
    in-sample edge, weighting the two sleeves by their best in-sample Sharpe:

    * On mean-reverting markets (FX) it loads up on the mean-reversion sleeve.
    * On trending markets (crypto, many commodities) it loads up on the trend
      sleeve.
    * If **neither** style clears ``min_is_sharpe`` it goes flat.

    This is the same "trade your edge, sit out when it's gone" logic as the FX
    selector, generalized so a single design works across asset classes. Only
    trailing training data is ever used, so it is safe for forward testing.
    """

    def _sleeve(pool):
        scored = _score_pool(pool, backtester, _sleeve.train)
        scored.sort(key=lambda x: x[0], reverse=True)
        if not scored or scored[0][0] < min_is_sharpe:
            return None, 0.0
        chosen = [t for t in scored if t[0] > 0][:top_k] or scored[:1]
        return _inv_vol_blend(chosen, name="blend"), float(scored[0][0])

    def select_fn(train: pd.DataFrame) -> Strategy:
        _sleeve.train = train
        sleeves, weights = [], []
        for pool_fn in (_trend_pool, _mean_reversion_pool):
            blend, score = _sleeve(pool_fn())
            if blend is not None:
                sleeves.append(blend)
                weights.append(score)
        if not sleeves:
            return Flat(name="Flat (no in-sample edge)")
        w = np.array(weights) / sum(weights)
        combo = EnsembleAverage(sleeves, weights=w, name=f"Adaptive[{len(sleeves)} style]")
        return VolatilityTarget(
            combo, target_vol=target_vol, max_leverage=max_leverage,
            name=f"VT-Adaptive@{target_vol:.0%}",
        )

    return select_fn


def make_confluence_selector(
    backtester: Backtester,
    pool_factory: Callable[[], Sequence[Strategy]] = fx_strategy_pool,
    top_k: int = 5,
    min_sharpe: float = 0.3,
    target_vol: float = 0.10,
    max_leverage: float = 3.0,
) -> Callable[[pd.DataFrame], Strategy]:
    """Build a training-data ``select_fn`` for walk-forward.

    On each training window it:

    1. backtests every pool candidate (net of the same OANDA costs),
    2. keeps up to ``top_k`` members whose in-sample Sharpe exceeds
       ``min_sharpe``,
    3. blends them inverse-vol weighted into an :class:`EnsembleAverage`, and
    4. wraps the blend in :class:`VolatilityTarget` at ``target_vol``.

    If no candidate qualifies, it returns :class:`Flat` (stay out) — capital
    preservation beats forcing a bad trade.
    """

    def select_fn(train: pd.DataFrame) -> Strategy:
        scored = []
        for strat in pool_factory():
            try:
                res = backtester.run(strat, train)
            except Exception:
                continue
            sharpe = res.metrics.get("sharpe", float("nan"))
            vol = res.metrics.get("ann_vol", float("nan"))
            if np.isfinite(sharpe) and np.isfinite(vol) and vol > 1e-6:
                scored.append((sharpe, vol, strat))

        scored.sort(key=lambda x: x[0], reverse=True)
        chosen = [(s, v, st) for (s, v, st) in scored if s >= min_sharpe][:top_k]
        if not chosen:
            return Flat(name="Flat (no edge in-sample)")

        inv_vol = np.array([1.0 / v for (_, v, _) in chosen])
        weights = inv_vol / inv_vol.sum()
        members = [st for (_, _, st) in chosen]
        ensemble = EnsembleAverage(members, weights=weights, name=f"Confluence({len(members)})")
        return VolatilityTarget(
            ensemble,
            target_vol=target_vol,
            max_leverage=max_leverage,
            name=f"VT-Confluence({len(members)})@{target_vol:.0%}",
        )

    return select_fn
