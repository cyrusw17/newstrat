"""Bollinger-band / z-score mean reversion."""
from __future__ import annotations

import numpy as np
import pandas as pd

from newstrat import indicators as ind
from newstrat.strategies.base import Strategy


class MeanReversion(Strategy):
    """Z-score mean reversion around a rolling mean.

    Enter long when price is ``entry_z`` standard deviations *below* its rolling
    mean (oversold) and exit when it reverts back through ``exit_z``. Optionally
    take symmetric shorts when overbought. Works best on range-bound, stationary
    series and is the workhorse behind pairs / statistical-arbitrage trading.
    """

    def __init__(
        self,
        window: int = 20,
        entry_z: float = 1.0,
        exit_z: float = 0.0,
        allow_short: bool = True,
    ) -> None:
        self.window = window
        self.entry_z = entry_z
        self.exit_z = exit_z
        self.allow_short = allow_short
        self.name = f"MeanRev z{entry_z:g}/{window}"

    def generate_signals(self, prices: pd.DataFrame) -> pd.Series:
        close = prices["close"]
        z = ind.zscore(close, self.window)

        position = np.zeros(len(z))
        current = 0.0
        z_values = z.to_numpy()
        for i, zv in enumerate(z_values):
            if np.isnan(zv):
                current = 0.0
            elif current == 0.0:
                if zv <= -self.entry_z:
                    current = 1.0
                elif self.allow_short and zv >= self.entry_z:
                    current = -1.0
            elif current > 0.0 and zv >= -self.exit_z:
                current = 0.0
            elif current < 0.0 and zv <= self.exit_z:
                current = 0.0
            position[i] = current

        return pd.Series(position, index=prices.index, name="signal")
