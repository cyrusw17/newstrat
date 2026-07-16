"""Time-series (absolute) momentum."""
from __future__ import annotations

import pandas as pd

from newstrat.strategies.base import Strategy


class Momentum(Strategy):
    """Time-series momentum ("trend is your friend").

    Go long when the trailing ``lookback``-day return is positive, otherwise
    go flat (or short). Documented extensively by Moskowitz, Ooi & Pedersen
    (2012) across asset classes.
    """

    def __init__(self, lookback: int = 126, allow_short: bool = False) -> None:
        self.lookback = lookback
        self.allow_short = allow_short
        self.name = f"Momentum {lookback}d"

    def generate_signals(self, prices: pd.DataFrame) -> pd.Series:
        close = prices["close"]
        trailing = close.pct_change(self.lookback)
        if self.allow_short:
            signal = trailing.apply(lambda x: 1.0 if x > 0 else -1.0)
        else:
            signal = (trailing > 0).astype(float)
        signal[trailing.isna()] = 0.0
        return pd.Series(signal, index=prices.index, name="signal")
