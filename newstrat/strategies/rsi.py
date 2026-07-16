"""RSI mean-reversion strategy."""
from __future__ import annotations

import numpy as np
import pandas as pd

from newstrat import indicators as ind
from newstrat.strategies.base import Strategy


class RSIReversion(Strategy):
    """Relative Strength Index contrarian strategy.

    Buy when RSI falls below ``lower`` (oversold), exit when it recovers past
    ``exit_level``; optionally short when RSI exceeds ``upper`` (overbought).
    Popularized by Larry Connors for short-term equity mean reversion.
    """

    def __init__(
        self,
        window: int = 14,
        lower: float = 30.0,
        upper: float = 70.0,
        exit_level: float = 50.0,
        allow_short: bool = False,
    ) -> None:
        self.window = window
        self.lower = lower
        self.upper = upper
        self.exit_level = exit_level
        self.allow_short = allow_short
        self.name = f"RSI {window} ({lower:g}/{upper:g})"

    def generate_signals(self, prices: pd.DataFrame) -> pd.Series:
        rsi = ind.rsi(prices["close"], self.window).to_numpy()

        position = np.zeros(len(rsi))
        current = 0.0
        for i, r in enumerate(rsi):
            if np.isnan(r):
                current = 0.0
            elif current == 0.0:
                if r <= self.lower:
                    current = 1.0
                elif self.allow_short and r >= self.upper:
                    current = -1.0
            elif current > 0.0 and r >= self.exit_level:
                current = 0.0
            elif current < 0.0 and r <= self.exit_level:
                current = 0.0
            position[i] = current

        return pd.Series(position, index=prices.index, name="signal")
