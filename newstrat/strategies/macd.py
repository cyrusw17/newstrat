"""MACD trend-following strategy."""
from __future__ import annotations

import pandas as pd

from newstrat import indicators as ind
from newstrat.strategies.base import Strategy


class MACDTrend(Strategy):
    """MACD signal-line crossover.

    Long when the MACD line is above its signal line (bullish momentum), flat
    or short otherwise. A smoothed momentum oscillator that reacts faster than
    a raw long-window moving-average crossover.
    """

    def __init__(
        self,
        fast: int = 12,
        slow: int = 26,
        signal: int = 9,
        allow_short: bool = False,
    ) -> None:
        self.fast = fast
        self.slow = slow
        self.signal = signal
        self.allow_short = allow_short
        self.name = f"MACD {fast}/{slow}/{signal}"

    def generate_signals(self, prices: pd.DataFrame) -> pd.Series:
        m = ind.macd(prices["close"], self.fast, self.slow, self.signal)
        bullish = m["macd"] > m["signal"]
        if self.allow_short:
            sig = bullish.map({True: 1.0, False: -1.0})
        else:
            sig = bullish.astype(float)
        sig[m["macd"].isna() | m["signal"].isna()] = 0.0
        return pd.Series(sig, index=prices.index, name="signal")
