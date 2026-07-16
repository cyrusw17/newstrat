"""Performance metrics for strategy equity curves / return streams."""
from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def cagr(equity: pd.Series, periods_per_year: int = TRADING_DAYS) -> float:
    """Compound annual growth rate from an equity curve."""
    equity = equity.dropna()
    if len(equity) < 2 or equity.iloc[0] <= 0:
        return float("nan")
    years = len(equity) / periods_per_year
    if years <= 0:
        return float("nan")
    return float((equity.iloc[-1] / equity.iloc[0]) ** (1.0 / years) - 1.0)


def annualized_return(returns: pd.Series, periods_per_year: int = TRADING_DAYS) -> float:
    returns = returns.dropna()
    if returns.empty:
        return float("nan")
    return float(returns.mean() * periods_per_year)


def annualized_vol(returns: pd.Series, periods_per_year: int = TRADING_DAYS) -> float:
    returns = returns.dropna()
    if returns.empty:
        return float("nan")
    return float(returns.std(ddof=1) * np.sqrt(periods_per_year))


def sharpe_ratio(
    returns: pd.Series, risk_free: float = 0.0, periods_per_year: int = TRADING_DAYS
) -> float:
    """Annualized Sharpe ratio."""
    returns = returns.dropna()
    if returns.empty:
        return float("nan")
    rf_per_period = risk_free / periods_per_year
    excess = returns - rf_per_period
    sd = excess.std(ddof=1)
    if sd == 0 or np.isnan(sd):
        return float("nan")
    return float(excess.mean() / sd * np.sqrt(periods_per_year))


def sortino_ratio(
    returns: pd.Series, risk_free: float = 0.0, periods_per_year: int = TRADING_DAYS
) -> float:
    """Annualized Sortino ratio (downside-deviation adjusted)."""
    returns = returns.dropna()
    if returns.empty:
        return float("nan")
    rf_per_period = risk_free / periods_per_year
    excess = returns - rf_per_period
    downside = excess[excess < 0]
    dd = np.sqrt((downside**2).mean()) if not downside.empty else 0.0
    if dd == 0 or np.isnan(dd):
        return float("nan")
    return float(excess.mean() / dd * np.sqrt(periods_per_year))


def max_drawdown(equity: pd.Series) -> float:
    """Maximum peak-to-trough drawdown (negative number)."""
    equity = equity.dropna()
    if equity.empty:
        return float("nan")
    running_max = equity.cummax()
    drawdown = equity / running_max - 1.0
    return float(drawdown.min())


def calmar_ratio(equity: pd.Series, periods_per_year: int = TRADING_DAYS) -> float:
    mdd = max_drawdown(equity)
    if mdd == 0 or np.isnan(mdd):
        return float("nan")
    return float(cagr(equity, periods_per_year) / abs(mdd))


def performance_metrics(
    returns: pd.Series,
    equity: pd.Series,
    position: pd.Series | None = None,
    trades: int | None = None,
    periods_per_year: int = TRADING_DAYS,
) -> dict:
    """Assemble a dictionary of headline performance statistics."""
    returns = returns.dropna()
    total_return = float(equity.dropna().iloc[-1] - 1.0) if not equity.dropna().empty else float("nan")
    metrics = {
        "total_return": total_return,
        "cagr": cagr(equity, periods_per_year),
        "ann_return": annualized_return(returns, periods_per_year),
        "ann_vol": annualized_vol(returns, periods_per_year),
        "sharpe": sharpe_ratio(returns, periods_per_year=periods_per_year),
        "sortino": sortino_ratio(returns, periods_per_year=periods_per_year),
        "max_drawdown": max_drawdown(equity),
        "calmar": calmar_ratio(equity, periods_per_year),
    }
    if not returns.empty:
        metrics["win_rate"] = float((returns > 0).mean())
    if position is not None:
        metrics["exposure"] = float(position.abs().clip(upper=1).mean())
    if trades is not None:
        metrics["trades"] = int(trades)
    return metrics
