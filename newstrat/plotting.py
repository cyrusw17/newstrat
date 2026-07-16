"""Plotting helpers for research output (matplotlib, headless-safe)."""
from __future__ import annotations

from typing import Iterable

import matplotlib

matplotlib.use("Agg")  # headless backend for servers / CI
import matplotlib.pyplot as plt  # noqa: E402

from newstrat.backtest.engine import BacktestResult  # noqa: E402


def plot_equity_curves(
    results: Iterable[BacktestResult],
    title: str = "Strategy equity curves",
    outfile: str | None = None,
):
    """Plot equity curves for one or more backtest results."""
    fig, ax = plt.subplots(figsize=(11, 6))
    for res in results:
        ax.plot(res.equity.index, res.equity.values, label=res.name, linewidth=1.4)
    ax.set_title(title)
    ax.set_ylabel("Growth of $1")
    ax.set_xlabel("Date")
    ax.set_yscale("log")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    if outfile:
        fig.savefig(outfile, dpi=130)
    return fig, ax
