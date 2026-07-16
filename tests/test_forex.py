import numpy as np
import pandas as pd

from newstrat.backtest import Backtester, WalkForward
from newstrat.data import load_synthetic
from newstrat.strategies import (
    MeanReversion,
    Momentum,
    TrendFilter,
    EfficiencyGate,
    RiskSizer,
    BuyAndHold,
    Flat,
)
from newstrat import forex
from newstrat import indicators as ind


def _prices(seed=21):
    return load_synthetic(start="2016-01-01", end="2022-01-01", seed=seed)


def test_efficiency_ratio_bounds_and_trend():
    # A pure ramp is maximally efficient (ER ~ 1).
    ramp = pd.Series(np.arange(200, dtype=float))
    er = ind.efficiency_ratio(ramp, 20).dropna()
    assert (er > 0.99).all()
    assert (er <= 1.0 + 1e-9).all()


def test_trend_filter_blocks_counter_trend():
    prices = _prices()
    base = MeanReversion(window=10, entry_z=1.0, allow_short=True)
    tf = TrendFilter(base, window=100, band=0.0)
    raw = base.generate_signals(prices).reindex(prices.index).ffill().fillna(0.0)
    filt = tf.generate_signals(prices)
    # Filter may only reduce/zero magnitude, never create a bigger position.
    assert (filt.abs() <= raw.abs() + 1e-9).all()


def test_efficiency_gate_range_semantics():
    prices = _prices()
    base = MeanReversion(window=10, entry_z=1.0, allow_short=True)
    raw = base.generate_signals(prices).reindex(prices.index).ffill().fillna(0.0)
    er = ind.efficiency_ratio(prices["close"], 20)
    rng = EfficiencyGate(base, window=20, threshold=0.35, regime="range").generate_signals(prices)

    ranging = er <= 0.35
    trending = er > 0.35
    # In ranging bars the base signal passes through; in trending bars it's off.
    assert np.allclose(rng[ranging.fillna(False)].to_numpy(), raw[ranging.fillna(False)].to_numpy())
    assert np.allclose(rng[trending.fillna(False)].to_numpy(), 0.0)


def test_meanrev_selector_gates_out_when_no_edge():
    prices = _prices()
    bt = Backtester(cost_bps=1.0, max_leverage=2.0)
    # An impossibly high in-sample Sharpe bar -> always sit out (Flat).
    sel = forex.make_meanrev_selector(bt, min_is_sharpe=99.0)
    strat = sel(prices)
    assert isinstance(strat, Flat)


def test_fx_walkforward_smoke():
    prices = _prices()
    bt = Backtester(cost_bps=0.6, max_leverage=3.0)
    sel = forex.make_meanrev_selector(bt, min_is_sharpe=0.0, target_vol=0.10, max_leverage=3.0)
    wf = WalkForward(test_months=3, train_months=12, anchored=False, min_train_months=12)
    res = wf.run(prices, sel, bt)
    assert len(res.windows) >= 4
    assert np.isfinite(res.metrics["sharpe"])
    assert res.position.abs().max() <= 3.0 + 1e-9


def test_trend_and_adaptive_selectors_run():
    prices = _prices()
    bt = Backtester(cost_bps=1.0, max_leverage=3.0)
    for sel in (
        forex.make_trend_selector(bt, min_is_sharpe=0.0),
        forex.make_adaptive_selector(bt, min_is_sharpe=0.0),
    ):
        strat = sel(prices)
        sig = strat.generate_signals(prices)
        assert len(sig) == len(prices)


def test_risk_sizer_caps_leverage_and_scales_inversely_with_vol():
    prices = _prices()
    rs = RiskSizer(BuyAndHold(), risk_per_trade=0.03, atr_mult=2.0, max_leverage=50.0)
    sig = rs.generate_signals(prices).dropna()
    # Never exceeds the leverage cap, and is non-negative for an always-long base.
    assert sig.max() <= 50.0 + 1e-9
    assert (sig >= -1e-9).all()
    # Higher per-trade risk -> larger positions everywhere.
    rs_big = RiskSizer(BuyAndHold(), risk_per_trade=0.06, atr_mult=2.0, max_leverage=50.0)
    big = rs_big.generate_signals(prices).dropna()
    assert big.mean() > sig.mean()


def test_asset_classes_metadata_wellformed():
    for name, meta in forex.ASSET_CLASSES.items():
        assert meta["pairs"] and isinstance(meta["pairs"], list)
        assert meta["periods_per_year"] in (252, 365)
        assert meta["cost"] in ("oanda_fx", "cfd")
        assert meta["mode"] in ("meanrev_gated", "trend_gated", "adaptive")
    # Crypto trades 365 days/year and uses a trend style.
    assert forex.ASSET_CLASSES["crypto"]["periods_per_year"] == 365
    assert forex.ASSET_CLASSES["crypto"]["mode"] == "trend_gated"
