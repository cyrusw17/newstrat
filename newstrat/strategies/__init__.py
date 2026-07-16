"""Library of documented quantitative trading strategies."""
from newstrat.strategies.base import Strategy
from newstrat.strategies.buy_and_hold import BuyAndHold
from newstrat.strategies.sma_crossover import SMACrossover
from newstrat.strategies.momentum import Momentum
from newstrat.strategies.mean_reversion import MeanReversion
from newstrat.strategies.rsi import RSIReversion
from newstrat.strategies.macd import MACDTrend
from newstrat.strategies.breakout import DonchianBreakout
from newstrat.strategies.combinators import (
    Flat,
    EnsembleAverage,
    MajorityVote,
    ConfluenceGate,
    RegimeSwitch,
    TrendFilter,
    EfficiencyGate,
    VolatilityTarget,
    RiskSizer,
)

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


def confluence_suite() -> list[Strategy]:
    """A suite of *combined* strategies for studying confluence effects.

    Each entry blends several base strategies from :func:`default_suite`.
    """
    trend = [
        SMACrossover(fast=50, slow=200),
        Momentum(lookback=126),
        MACDTrend(),
        DonchianBreakout(entry=20, exit=10),
    ]
    mean_rev = [
        MeanReversion(window=20, entry_z=1.0),
        RSIReversion(window=14, lower=30, upper=70),
    ]
    members = trend + mean_rev

    return [
        EnsembleAverage(members, name="Ensemble (all 6)"),
        EnsembleAverage(trend, name="Ensemble (trend only)"),
        MajorityVote(members, name="Majority vote (6)"),
        ConfluenceGate(members, min_agree=4, name="Confluence gate (>=4/6)"),
        RegimeSwitch(
            trend=Momentum(lookback=126),
            mean_reversion=RSIReversion(window=14, lower=30, upper=70),
            name="Regime switch (mom/rsi)",
        ),
        VolatilityTarget(
            EnsembleAverage(members, name="Ensemble"),
            target_vol=0.15,
            max_leverage=3.0,
            name="Vol-target ensemble @15%",
        ),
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
    "Flat",
    "EnsembleAverage",
    "MajorityVote",
    "ConfluenceGate",
    "RegimeSwitch",
    "TrendFilter",
    "EfficiencyGate",
    "VolatilityTarget",
    "RiskSizer",
    "REGISTRY",
    "default_suite",
    "confluence_suite",
]
