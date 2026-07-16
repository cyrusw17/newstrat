"""Buy-and-hold benchmark."""
from __future__ import annotations

import pandas as pd

from newstrat.strategies.base import Strategy


class BuyAndHold(Strategy):
    """Always fully long. The benchmark every active strategy must beat."""

    def __init__(self) -> None:
        self.name = "Buy & Hold"

    def generate_signals(self, prices: pd.DataFrame) -> pd.Series:
        return pd.Series(1.0, index=prices.index, name="signal")
