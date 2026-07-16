"""Vectorized backtesting engine and performance analytics."""
from newstrat.backtest.engine import Backtester, BacktestResult
from newstrat.backtest.metrics import performance_metrics

__all__ = ["Backtester", "BacktestResult", "performance_metrics"]
