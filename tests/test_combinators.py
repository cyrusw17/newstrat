import numpy as np
import pandas as pd

from newstrat.backtest import Backtester
from newstrat.data import load_synthetic
from newstrat.strategies import (
    BuyAndHold,
    Momentum,
    RSIReversion,
    SMACrossover,
    MeanReversion,
    EnsembleAverage,
    MajorityVote,
    ConfluenceGate,
    RegimeSwitch,
    VolatilityTarget,
    confluence_suite,
)


def _prices(seed=5):
    return load_synthetic(start="2010-01-01", end="2022-01-01", seed=seed)


def test_ensemble_average_is_mean_of_members():
    prices = _prices()
    members = [BuyAndHold(), BuyAndHold()]
    ens = EnsembleAverage(members)
    sig = ens.generate_signals(prices)
    # Two always-long members -> average is 1.0 everywhere.
    assert np.allclose(sig.to_numpy(), 1.0)


def test_ensemble_weights_validation():
    try:
        EnsembleAverage([BuyAndHold()], weights=[0.5, 0.5])
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for mismatched weights")


def test_majority_vote_bounds():
    prices = _prices()
    vote = MajorityVote([SMACrossover(10, 30), Momentum(60), RSIReversion()])
    sig = vote.generate_signals(prices)
    assert sig.abs().max() <= 1.0 + 1e-9


def test_confluence_gate_flat_when_no_agreement():
    prices = _prices()
    # Require all 3 to agree; position must never exceed 1 and be 0 when split.
    gate = ConfluenceGate([SMACrossover(10, 30), Momentum(60), MeanReversion()], min_agree=3)
    sig = gate.generate_signals(prices)
    assert sig.abs().max() <= 1.0 + 1e-9
    assert (sig == 0).any()


def test_regime_switch_matches_a_member_each_bar():
    prices = _prices()
    trend = Momentum(126)
    mr = RSIReversion()
    rs = RegimeSwitch(trend=trend, mean_reversion=mr)
    sig = rs.generate_signals(prices)
    t = trend.generate_signals(prices).reindex(prices.index).ffill().fillna(0.0)
    m = mr.generate_signals(prices).reindex(prices.index).ffill().fillna(0.0)
    # Every value must equal either the trend or the mean-reversion signal.
    matches = np.isclose(sig, t) | np.isclose(sig, m)
    assert matches.all()


def test_volatility_target_can_lever_above_one():
    prices = _prices()
    vt = VolatilityTarget(BuyAndHold(), target_vol=0.30, max_leverage=3.0)
    sig = vt.generate_signals(prices)
    assert sig.max() > 1.0  # low-vol synthetic path should lever up
    assert sig.max() <= 3.0 + 1e-9


def test_confluence_suite_runs_end_to_end():
    prices = _prices()
    bt = Backtester(max_leverage=3.0)
    table = bt.compare(confluence_suite(), prices)
    assert len(table) == len(confluence_suite())
    assert "sharpe" in table.columns
    assert not table["sharpe"].isna().all()
