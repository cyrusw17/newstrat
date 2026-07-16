"""Performance metrics for strategy equity curves / return streams."""
from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def cagr(equity: pd.Series, periods_per_year: int = TRADING_DAYS) -> float:
    """Compound annual growth rate from an equity curve."""
    equity = equity.dropna()
    if len(equity) < 2 or equity.iloc[0] <= 0 or equity.iloc[-1] <= 0:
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


def trade_stats(position: pd.Series, returns: pd.Series) -> dict:
    """Per-*trade* statistics from an aligned (held) position and net returns.

    A "trade" is a maximal run of bars with a constant, non-zero position sign
    (flat breaks a trade; a long->short flip starts a new one). Each trade's PnL
    is the compounded net return over the bars it was held. Returns a dict with
    the trade count, **win rate**, average win/loss, payoff ratio, profit
    factor and expectancy — the numbers a discretionary trader cares about.
    """
    sign = np.sign(position).fillna(0.0).to_numpy()
    rets = returns.reindex(position.index).fillna(0.0).to_numpy()

    pnls = []
    cur_sign = 0.0
    growth = 1.0
    for s, r in zip(sign, rets):
        if s != cur_sign:  # regime/side changed -> close any open trade
            if cur_sign != 0.0:
                pnls.append(growth - 1.0)
            cur_sign = s
            growth = 1.0
        if cur_sign != 0.0:
            growth *= (1.0 + r)
    if cur_sign != 0.0:
        pnls.append(growth - 1.0)

    pnls = np.array(pnls, dtype=float)
    n = len(pnls)
    if n == 0:
        return {"trades": 0, "win_rate": float("nan")}

    wins = pnls[pnls > 0]
    losses = pnls[pnls < 0]
    avg_win = float(wins.mean()) if wins.size else 0.0
    avg_loss = float(losses.mean()) if losses.size else 0.0
    gross_win = float(wins.sum())
    gross_loss = float(-losses.sum())
    return {
        "trades": int(n),
        "win_rate": float((pnls > 0).mean()),
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "payoff_ratio": float(avg_win / abs(avg_loss)) if avg_loss != 0 else float("nan"),
        "profit_factor": float(gross_win / gross_loss) if gross_loss > 0 else float("inf"),
        "expectancy": float(pnls.mean()),
        "worst_trade": float(pnls.min()),
        "best_trade": float(pnls.max()),
    }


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
