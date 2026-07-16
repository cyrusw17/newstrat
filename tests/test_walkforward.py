import numpy as np
import pandas as pd

from newstrat.backtest import Backtester, WalkForward
from newstrat.backtest.walkforward import _count_entries
from newstrat.data import load_synthetic
from newstrat.strategies import BuyAndHold, MeanReversion, Flat


def test_count_entries_ignores_size_rebalances():
    # flat -> long (1 entry), stays long while size changes (no new entry),
    # long -> short (1 entry), short -> flat (0 entries).
    pos = pd.Series([0, 1, 0.5, 0.7, -1, 0], index=pd.RangeIndex(6))
    assert _count_entries(pos) == 2


def test_walkforward_only_uses_training_data():
    prices = load_synthetic(start="2018-01-01", end="2023-01-01", seed=11)
    seen_ends = []

    def select_fn(train):
        seen_ends.append(train.index.max())
        return MeanReversion(window=20, entry_z=1.0)

    wf = WalkForward(test_months=3, min_train_months=12, anchored=True)
    bt = Backtester(cost_bps=1.0, max_leverage=2.0)
    res = wf.run(prices, select_fn, bt)

    # Each training window must end strictly before its test window starts.
    assert len(res.windows) >= 4
    assert res.windows["train_end"].lt(res.windows["test_start"]).all()
    assert "sharpe" in res.metrics
    assert 0.0 <= res.metrics["pct_windows_positive"] <= 1.0


def test_walkforward_flat_strategy_is_flat_oos():
    prices = load_synthetic(start="2018-01-01", end="2022-01-01", seed=12)
    wf = WalkForward(test_months=3, min_train_months=12)
    bt = Backtester()
    res = wf.run(prices, lambda train: Flat(), bt)
    assert np.allclose(res.returns.to_numpy(), 0.0)
    assert res.metrics["trades"] == 0


def test_walkforward_rolling_vs_anchored_window_lengths():
    prices = load_synthetic(start="2016-01-01", end="2022-01-01", seed=13)
    bt = Backtester()
    anchored = WalkForward(anchored=True, min_train_months=12).run(prices, lambda t: BuyAndHold(), bt)
    rolling = WalkForward(anchored=False, train_months=12, min_train_months=12).run(prices, lambda t: BuyAndHold(), bt)
    # Both should produce the same OOS windows / index.
    assert len(anchored.windows) == len(rolling.windows)
