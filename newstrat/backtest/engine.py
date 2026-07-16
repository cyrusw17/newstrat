"""A simple, correct, vectorized backtesting engine.

Design
------
* A :class:`~newstrat.strategies.base.Strategy` turns an OHLCV frame into a
  ``target position`` series in the range ``[-1, 1]`` (``+1`` fully long,
  ``0`` flat, ``-1`` fully short).
* To avoid look-ahead bias the target position is **shifted by one bar**: the
  signal computed using data up to close of day *t* is only acted upon at day
  *t+1*.
* Strategy return on day *t* = ``position[t-1] * asset_return[t]`` minus
  transaction costs charged whenever the position changes.

The engine is intentionally vectorized (no per-bar Python loop) which keeps it
fast and easy to reason about for daily research.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from newstrat.backtest.metrics import TRADING_DAYS, performance_metrics


@dataclass
class BacktestResult:
    """Container for the output of a single backtest run."""

    name: str
    prices: pd.DataFrame
    position: pd.Series          # position actually held each bar (already lagged)
    returns: pd.Series           # per-bar strategy returns (net of costs)
    equity: pd.Series            # cumulative equity curve, starts at 1.0
    metrics: dict

    def summary(self) -> pd.Series:
        return pd.Series(self.metrics, name=self.name)


class Backtester:
    """Vectorized backtester for a single instrument.

    Parameters
    ----------
    cost_bps:
        Round-trip-agnostic transaction cost in **basis points of turnover**,
        charged on the absolute change in position (1 bp = 0.01%).
    periods_per_year:
        Annualization factor (252 for daily data).
    price_col:
        Which price column strategy returns are computed on.
    max_leverage:
        Positions are clipped to ``[-max_leverage, max_leverage]``. Defaults to
        ``1.0`` (fully-invested, no leverage). Raise it to let volatility-target
        or risk-parity style overlays scale exposure up for higher yield.
    """

    def __init__(
        self,
        cost_bps: float = 1.0,
        periods_per_year: int = TRADING_DAYS,
        price_col: str = "close",
        max_leverage: float = 1.0,
    ) -> None:
        self.cost_bps = float(cost_bps)
        self.periods_per_year = int(periods_per_year)
        self.price_col = price_col
        self.max_leverage = float(max_leverage)

    def run(self, strategy, prices: pd.DataFrame) -> BacktestResult:
        """Run ``strategy`` over ``prices`` and return a :class:`BacktestResult`."""
        if self.price_col not in prices.columns:
            raise ValueError(f"prices missing '{self.price_col}' column")

        raw_signal = strategy.generate_signals(prices).reindex(prices.index)
        raw_signal = raw_signal.ffill().fillna(0.0).clip(
            -self.max_leverage, self.max_leverage
        )

        # Lag by one bar: act on the signal on the *next* bar.
        position = raw_signal.shift(1).fillna(0.0)

        asset_returns = prices[self.price_col].pct_change().fillna(0.0)
        gross = position * asset_returns

        turnover = position.diff().abs().fillna(position.abs())
        costs = turnover * (self.cost_bps / 1e4)
        net = gross - costs

        equity = (1.0 + net).cumprod()
        trades = int((position.diff().fillna(position).abs() > 1e-12).sum())

        metrics = performance_metrics(
            returns=net,
            equity=equity,
            position=position,
            trades=trades,
            periods_per_year=self.periods_per_year,
        )

        return BacktestResult(
            name=getattr(strategy, "name", strategy.__class__.__name__),
            prices=prices,
            position=position,
            returns=net,
            equity=equity,
            metrics=metrics,
        )

    def compare(self, strategies, prices: pd.DataFrame) -> pd.DataFrame:
        """Run several strategies and return a metrics table (one row each)."""
        rows = {}
        for strat in strategies:
            result = self.run(strat, prices)
            rows[result.name] = result.metrics
        table = pd.DataFrame(rows).T
        return table
