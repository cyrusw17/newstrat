import numpy as np
import pandas as pd

from newstrat.backtest import Backtester
from newstrat.data import load_synthetic
from newstrat.strategies import BuyAndHold, SMACrossover, default_suite


def test_synthetic_data_is_deterministic():
    a = load_synthetic("SYN", start="2018-01-01", end="2020-01-01", seed=7)
    b = load_synthetic("SYN", start="2018-01-01", end="2020-01-01", seed=7)
    pd.testing.assert_frame_equal(a, b)
    assert list(a.columns) == ["open", "high", "low", "close", "volume"]
    assert (a["high"] >= a["low"]).all()


def test_buy_and_hold_matches_underlying_return():
    prices = load_synthetic(start="2015-01-01", end="2020-01-01", seed=1)
    # No transaction costs -> buy & hold equity should track cumulative return.
    bt = Backtester(cost_bps=0.0)
    res = bt.run(BuyAndHold(), prices)
    underlying = prices["close"].iloc[-1] / prices["close"].iloc[0] - 1.0
    assert abs(res.metrics["total_return"] - underlying) < 1e-6


def test_no_lookahead_first_position_is_zero():
    prices = load_synthetic(start="2015-01-01", end="2018-01-01", seed=2)
    bt = Backtester()
    res = bt.run(SMACrossover(fast=10, slow=30), prices)
    # Signals are lagged, so the very first held position must be flat.
    assert res.position.iloc[0] == 0.0


def test_metrics_present_for_full_suite():
    prices = load_synthetic(start="2012-01-01", end="2022-01-01", seed=3)
    bt = Backtester()
    table = bt.compare(default_suite(), prices)
    for col in ["sharpe", "max_drawdown", "cagr", "total_return"]:
        assert col in table.columns
    assert not table["sharpe"].isna().all()


def test_stop_loss_caps_trade_loss():
    # Construct a steady down-trend; a long position should be stopped out.
    idx = pd.bdate_range("2020-01-01", periods=60)
    close = pd.Series(100.0 * (0.99 ** np.arange(60)), index=idx)  # -1%/day
    prices = pd.DataFrame({"open": close, "high": close, "low": close,
                           "close": close, "volume": 1.0}, index=idx)

    class AlwaysLong(SMACrossover):
        def __init__(self):
            self.name = "AlwaysLong"
        def generate_signals(self, p):
            return pd.Series(1.0, index=p.index)

    no_stop = Backtester(cost_bps=0.0).run(AlwaysLong(), prices)
    stopped = Backtester(cost_bps=0.0, stop_loss=0.08).run(AlwaysLong(), prices)
    # With a stop the total loss is much smaller and the position goes flat.
    assert stopped.equity.iloc[-1] > no_stop.equity.iloc[-1]
    assert (stopped.position.iloc[-5:] == 0).all()


def test_positions_bounded():
    prices = load_synthetic(start="2015-01-01", end="2019-01-01", seed=4)
    bt = Backtester()
    for strat in default_suite():
        res = bt.run(strat, prices)
        assert res.position.abs().max() <= 1.0 + 1e-9
