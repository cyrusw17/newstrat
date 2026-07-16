"""Moving-average crossover (trend following)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from newstrat import indicators as ind
from newstrat.strategies.base import Strategy


class SMACrossover(Strategy):
    """Classic dual moving-average crossover.

    Long when the fast SMA is above the slow SMA, flat (or short) otherwise.
    A staple trend-following rule: it captures sustained trends at the cost of
    whipsaws in choppy, range-bound markets.
    """

    def __init__(self, fast: int = 50, slow: int = 200, allow_short: bool = False) -> None:
        if fast >= slow:
            raise ValueError("fast window must be < slow window")
        self.fast = fast
        self.slow = slow
        self.allow_short = allow_short
        self.name = f"SMA {fast}/{slow}"

    def generate_signals(self, prices: pd.DataFrame) -> pd.Series:
        close = prices["close"]
        fast = ind.sma(close, self.fast)
        slow = ind.sma(close, self.slow)
        long = (fast > slow).astype(float)
        if self.allow_short:
            signal = np.where(fast > slow, 1.0, -1.0)
            signal = pd.Series(signal, index=prices.index)
            signal[slow.isna() | fast.isna()] = 0.0
        else:
            signal = long
            signal[slow.isna() | fast.isna()] = 0.0
        return pd.Series(signal, index=prices.index, name="signal")
