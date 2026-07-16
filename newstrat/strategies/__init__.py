"""Library of documented quantitative trading strategies."""
from newstrat.strategies.base import Strategy
from newstrat.strategies.buy_and_hold import BuyAndHold
from newstrat.strategies.sma_crossover import SMACrossover
from newstrat.strategies.momentum import Momentum
from newstrat.strategies.mean_reversion import MeanReversion
from newstrat.strategies.rsi import RSIReversion
from newstrat.strategies.macd import MACDTrend
from newstrat.strategies.breakout import DonchianBreakout

#: Registry used by the CLI (``scripts/run_backtest.py``).
REGISTRY = {
    "buy_and_hold": BuyAndHold,
    "sma": SMACrossover,
    "momentum": Momentum,
    "mean_reversion": MeanReversion,
    "rsi": RSIReversion,
    "macd": MACDTrend,
    "breakout": DonchianBreakout,
}


def default_suite() -> list[Strategy]:
    """A ready-made comparison suite spanning trend and mean-reversion styles."""
    return [
        BuyAndHold(),
        SMACrossover(fast=50, slow=200),
        Momentum(lookback=126),
        MACDTrend(),
        DonchianBreakout(entry=20, exit=10),
        MeanReversion(window=20, entry_z=1.0),
        RSIReversion(window=14, lower=30, upper=70),
    ]


__all__ = [
    "Strategy",
    "BuyAndHold",
    "SMACrossover",
    "Momentum",
    "MeanReversion",
    "RSIReversion",
    "MACDTrend",
    "DonchianBreakout",
    "REGISTRY",
    "default_suite",
]
