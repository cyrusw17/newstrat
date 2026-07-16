"""Donchian channel breakout (turtle-style trend following)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from newstrat import indicators as ind
from newstrat.strategies.base import Strategy


class DonchianBreakout(Strategy):
    """Channel breakout in the spirit of the Turtle Traders.

    Go long on a breakout above the rolling ``entry``-day high and exit on a
    breakdown below the rolling ``exit``-day low. Captures the fat right tail
    of sustained trends; expect many small losing whipsaws between big wins.
    """

    def __init__(self, entry: int = 20, exit: int = 10) -> None:
        self.entry = entry
        self.exit = exit
        self.name = f"Donchian {entry}/{exit}"

    def generate_signals(self, prices: pd.DataFrame) -> pd.Series:
        high, low, close = prices["high"], prices["low"], prices["close"]
        # Use prior bars only (shift) so the breakout level excludes today.
        entry_high = ind.donchian_channel(high, low, self.entry)["upper"].shift(1)
        exit_low = ind.donchian_channel(high, low, self.exit)["lower"].shift(1)

        c = close.to_numpy()
        eh = entry_high.to_numpy()
        el = exit_low.to_numpy()

        position = np.zeros(len(c))
        current = 0.0
        for i in range(len(c)):
            if np.isnan(eh[i]) or np.isnan(el[i]):
                current = 0.0
            elif current == 0.0 and c[i] > eh[i]:
                current = 1.0
            elif current > 0.0 and c[i] < el[i]:
                current = 0.0
            position[i] = current

        return pd.Series(position, index=prices.index, name="signal")
