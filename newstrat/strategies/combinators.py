"""Strategy combinators — tools for trading strategies *in confluence*.

These wrap several base :class:`~newstrat.strategies.base.Strategy` objects and
blend their signals in different ways. Combining low-correlation strategies is
the closest thing to a "free lunch" in quant finance: it raises the Sharpe of
the book without necessarily lowering return (diversification).

Combinators
-----------
* :class:`EnsembleAverage` - (weighted) average of member positions.
* :class:`MajorityVote`     - net directional vote across members.
* :class:`ConfluenceGate`   - only trade when enough members *agree*.
* :class:`RegimeSwitch`     - use a trend member when trending, a
  mean-reversion member when ranging.
* :class:`VolatilityTarget` - scale a member's exposure to a target vol
  (needs ``Backtester(max_leverage=...)`` to lever above 1x).
"""
from __future__ import annotations

from typing import Optional, Sequence

import numpy as np
import pandas as pd

from newstrat import indicators as ind
from newstrat.strategies.base import Strategy


def _stack_signals(strategies: Sequence[Strategy], prices: pd.DataFrame) -> pd.DataFrame:
    cols = {}
    for i, s in enumerate(strategies):
        name = getattr(s, "name", s.__class__.__name__)
        key = name if name not in cols else f"{name}#{i}"
        cols[key] = s.generate_signals(prices).reindex(prices.index).ffill().fillna(0.0)
    return pd.DataFrame(cols, index=prices.index)


class EnsembleAverage(Strategy):
    """(Weighted) average of member target positions.

    The workhorse confluence method: hold a diversified blend so that no single
    strategy's whipsaws dominate. With uncorrelated members the blended vol
    falls faster than the blended return, lifting Sharpe.
    """

    def __init__(
        self,
        strategies: Sequence[Strategy],
        weights: Optional[Sequence[float]] = None,
        name: Optional[str] = None,
    ) -> None:
        if not strategies:
            raise ValueError("need at least one strategy")
        self.strategies = list(strategies)
        if weights is None:
            weights = [1.0 / len(self.strategies)] * len(self.strategies)
        if len(weights) != len(self.strategies):
            raise ValueError("weights must match number of strategies")
        self.weights = np.asarray(weights, dtype=float)
        self.name = name or f"Ensemble({len(self.strategies)})"

    def generate_signals(self, prices: pd.DataFrame) -> pd.Series:
        sig = _stack_signals(self.strategies, prices)
        blended = sig.to_numpy() @ self.weights
        return pd.Series(blended, index=prices.index, name="signal")


class MajorityVote(Strategy):
    """Net directional vote: position = mean(sign(member signals)).

    Ranges in ``[-1, 1]``; ``+1`` means every member is long. A simple,
    robust confluence rule that ignores each member's conviction magnitude.
    """

    def __init__(self, strategies: Sequence[Strategy], name: Optional[str] = None) -> None:
        if not strategies:
            raise ValueError("need at least one strategy")
        self.strategies = list(strategies)
        self.name = name or f"Vote({len(self.strategies)})"

    def generate_signals(self, prices: pd.DataFrame) -> pd.Series:
        sig = np.sign(_stack_signals(self.strategies, prices).to_numpy())
        return pd.Series(sig.mean(axis=1), index=prices.index, name="signal")


class ConfluenceGate(Strategy):
    """Only take a position when at least ``min_agree`` members agree on sign.

    Below the agreement threshold the strategy stays flat. This trades *less
    often but with more conviction* — the essence of "confluence" trading:
    act only when independent signals line up.
    """

    def __init__(
        self,
        strategies: Sequence[Strategy],
        min_agree: Optional[int] = None,
        full_size: bool = False,
        name: Optional[str] = None,
    ) -> None:
        if not strategies:
            raise ValueError("need at least one strategy")
        self.strategies = list(strategies)
        self.min_agree = min_agree if min_agree is not None else (len(self.strategies) // 2 + 1)
        self.full_size = full_size
        self.name = name or f"Confluence(>={self.min_agree}/{len(self.strategies)})"

    def generate_signals(self, prices: pd.DataFrame) -> pd.Series:
        signs = np.sign(_stack_signals(self.strategies, prices).to_numpy())
        n_long = (signs > 0).sum(axis=1)
        n_short = (signs < 0).sum(axis=1)

        pos = np.zeros(len(prices))
        long_mask = n_long >= self.min_agree
        short_mask = n_short >= self.min_agree
        n = len(self.strategies)
        if self.full_size:
            pos[long_mask] = 1.0
            pos[short_mask] = -1.0
        else:
            pos[long_mask] = n_long[long_mask] / n
            pos[short_mask] = -n_short[short_mask] / n
        # If both thresholds somehow trip, net them out (stay flat).
        pos[long_mask & short_mask] = 0.0
        return pd.Series(pos, index=prices.index, name="signal")


class RegimeSwitch(Strategy):
    """Trade trend in trending regimes, mean reversion in ranging regimes.

    Regime is classified by the slope of a long moving average (default 200d):
    positive slope + price above the MA -> "trending" -> use ``trend``;
    otherwise -> "ranging" -> use ``mean_reversion``. Trend and mean reversion
    are negatively correlated across regimes, so switching between them is a
    powerful confluence.
    """

    def __init__(
        self,
        trend: Strategy,
        mean_reversion: Strategy,
        ma_window: int = 200,
        slope_window: int = 20,
        name: Optional[str] = None,
    ) -> None:
        self.trend = trend
        self.mean_reversion = mean_reversion
        self.ma_window = ma_window
        self.slope_window = slope_window
        self.name = name or "RegimeSwitch(trend/meanrev)"

    def generate_signals(self, prices: pd.DataFrame) -> pd.Series:
        close = prices["close"]
        ma = ind.sma(close, self.ma_window)
        slope = ma.diff(self.slope_window)
        trending = ((slope > 0) & (close > ma)).fillna(False)

        trend_sig = self.trend.generate_signals(prices).reindex(prices.index).ffill().fillna(0.0)
        mr_sig = self.mean_reversion.generate_signals(prices).reindex(prices.index).ffill().fillna(0.0)

        out = np.where(trending.to_numpy(), trend_sig.to_numpy(), mr_sig.to_numpy())
        return pd.Series(out, index=prices.index, name="signal")


class VolatilityTarget(Strategy):
    """Scale a member's exposure toward a target annualized volatility.

    ``scaled = base_signal * target_vol / realized_vol``. Combined with
    ``Backtester(max_leverage=...)`` this levers up calm, low-vol strategies
    for higher yield while capping risk in turbulent periods. A staple of
    "high-yielding" managed-futures / risk-premia books.
    """

    def __init__(
        self,
        strategy: Strategy,
        target_vol: float = 0.15,
        vol_window: int = 20,
        max_leverage: float = 3.0,
        periods_per_year: int = 252,
        name: Optional[str] = None,
    ) -> None:
        self.strategy = strategy
        self.target_vol = target_vol
        self.vol_window = vol_window
        self.max_leverage = max_leverage
        self.periods_per_year = periods_per_year
        base = getattr(strategy, "name", strategy.__class__.__name__)
        self.name = name or f"VolTarget({base}@{target_vol:.0%})"

    def generate_signals(self, prices: pd.DataFrame) -> pd.Series:
        base = self.strategy.generate_signals(prices).reindex(prices.index).ffill().fillna(0.0)
        rets = prices["close"].pct_change()
        realized = rets.rolling(self.vol_window, min_periods=self.vol_window).std(ddof=1)
        realized_ann = realized * np.sqrt(self.periods_per_year)
        scale = (self.target_vol / realized_ann).clip(upper=self.max_leverage)
        scale = scale.fillna(0.0)
        return (base * scale).rename("signal")
