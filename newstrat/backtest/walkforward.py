"""Walk-forward (out-of-sample) backtesting.

Walk-forward analysis is the professional standard for validating a systematic
strategy. Instead of fitting and reporting on the same data (which overfits),
you repeatedly:

1. **Train** on a window of history (choose parameters / select strategies).
2. **Test** on the *next*, unseen block of time (e.g. the following 3 months).
3. **Roll** the windows forward and repeat.

Only the concatenated **test** (out-of-sample) results are reported, so the
equity curve approximates what you would have actually experienced trading the
adaptive system live.

The training step is supplied by the caller as a ``select_fn(train_prices) ->
Strategy``. It must use *only* the training slice it is given — this module
guarantees it is never shown future data.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

from newstrat.backtest.engine import Backtester
from newstrat.backtest.metrics import performance_metrics
from newstrat.strategies.base import Strategy

SelectFn = Callable[[pd.DataFrame], Strategy]


def _count_entries(position: pd.Series, start=None, end=None) -> int:
    """Count discrete trade entries: transitions into a new nonzero side.

    flat->long, flat->short and long<->short flips each count as one trade;
    daily size rebalances at a constant sign do **not** count.
    """
    sign = np.sign(position).fillna(0.0)
    prev = sign.shift(1).fillna(0.0)
    entries = (sign != prev) & (sign != 0.0)
    if start is not None:
        entries = entries.loc[start:end]
    return int(entries.sum())


@dataclass
class WalkForwardResult:
    """Concatenated out-of-sample results of a walk-forward run."""

    returns: pd.Series           # OOS net returns (daily), concatenated
    position: pd.Series          # OOS positions held
    equity: pd.Series            # OOS equity curve (starts at 1.0)
    windows: pd.DataFrame        # per-window diagnostics
    metrics: dict = field(default_factory=dict)


class WalkForward:
    """Rolling / anchored walk-forward runner for a single instrument.

    Parameters
    ----------
    test_months:
        Length of each out-of-sample block (default 3 months).
    train_months:
        Length of the training window. Ignored when ``anchored=True``.
    anchored:
        If ``True`` (default) the training window expands from the start of the
        data (an "anchored" walk-forward). If ``False`` it is a fixed-length
        rolling window of ``train_months``.
    min_train_months:
        Minimum history required before the first test window.
    """

    def __init__(
        self,
        test_months: int = 3,
        train_months: int = 12,
        anchored: bool = True,
        min_train_months: int = 12,
    ) -> None:
        self.test_months = test_months
        self.train_months = train_months
        self.anchored = anchored
        self.min_train_months = min_train_months

    def _windows(self, index: pd.DatetimeIndex):
        start = index.min().normalize()
        end = index.max().normalize()
        first_test = (start + pd.DateOffset(months=self.min_train_months)).normalize()
        test_start = first_test
        while test_start <= end:
            test_end = (test_start + pd.DateOffset(months=self.test_months) - pd.DateOffset(days=1)).normalize()
            train_end = (test_start - pd.DateOffset(days=1)).normalize()
            if self.anchored:
                train_start = start
            else:
                train_start = (test_start - pd.DateOffset(months=self.train_months)).normalize()
            # Require some data actually present in the training range.
            if len(index[(index >= train_start) & (index <= train_end)]) >= 20:
                yield train_start, train_end, test_start, min(test_end, end)
            test_start = (test_start + pd.DateOffset(months=self.test_months)).normalize()

    def run(
        self,
        prices: pd.DataFrame,
        select_fn: SelectFn,
        backtester: Backtester,
    ) -> WalkForwardResult:
        oos_returns = []
        oos_positions = []
        rows = []

        for train_start, train_end, test_start, test_end in self._windows(prices.index):
            train = prices.loc[train_start:train_end]
            if train.empty:
                continue

            strategy = select_fn(train)

            # Run on all history up to test_end so indicators are warm, then
            # keep only the out-of-sample slice.
            hist = prices.loc[:test_end]
            result = backtester.run(strategy, hist)
            oos_ret = result.returns.loc[test_start:test_end]
            oos_pos = result.position.loc[test_start:test_end]
            if oos_ret.empty:
                continue

            oos_returns.append(oos_ret)
            oos_positions.append(oos_pos)

            # Per-window trade count = number of discrete trade *entries*
            # (transitions into a new long/short position), not daily size
            # rebalances. A flat->long, flat->short, or long<->short flip each
            # count as a new trade.
            pos_full = result.position.loc[:test_end]
            trades = _count_entries(pos_full, test_start, test_end)

            rows.append({
                "train_start": train_start.date(),
                "train_end": train_end.date(),
                "test_start": test_start.date(),
                "test_end": test_end.date(),
                "strategy": getattr(strategy, "name", strategy.__class__.__name__),
                "oos_return": float((1.0 + oos_ret).prod() - 1.0),
                "trades": trades,
            })

        if not oos_returns:
            raise ValueError("no out-of-sample windows produced results")

        returns = pd.concat(oos_returns).sort_index()
        returns = returns[~returns.index.duplicated(keep="first")]
        position = pd.concat(oos_positions).sort_index()
        position = position[~position.index.duplicated(keep="first")]
        equity = (1.0 + returns).cumprod()

        windows = pd.DataFrame(rows)
        metrics = performance_metrics(
            returns=returns,
            equity=equity,
            position=position,
            trades=int(windows["trades"].sum()),
            periods_per_year=backtester.periods_per_year,
        )
        metrics["oos_windows"] = len(windows)
        metrics["pct_windows_positive"] = float((windows["oos_return"] > 0).mean())

        return WalkForwardResult(
            returns=returns,
            position=position,
            equity=equity,
            windows=windows,
            metrics=metrics,
        )
