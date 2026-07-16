"""Vectorized backtesting engine and performance analytics."""
from newstrat.backtest.engine import Backtester, BacktestResult
from newstrat.backtest.metrics import performance_metrics
from newstrat.backtest.walkforward import WalkForward, WalkForwardResult

__all__ = [
    "Backtester",
    "BacktestResult",
    "performance_metrics",
    "WalkForward",
    "WalkForwardResult",
]
