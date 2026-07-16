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


def plot_correlation_heatmap(
    corr,
    title: str = "Strategy return correlations",
    outfile: str | None = None,
):
    """Render a correlation matrix as an annotated heatmap."""
    labels = list(corr.columns)
    fig, ax = plt.subplots(figsize=(1.1 * len(labels) + 3, 1.0 * len(labels) + 2))
    im = ax.imshow(corr.values, vmin=-1, vmax=1, cmap="RdBu_r")
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
    ax.set_yticklabels(labels, fontsize=8)
    for i in range(len(labels)):
        for j in range(len(labels)):
            val = corr.values[i, j]
            ax.text(
                j, i, f"{val:.2f}",
                ha="center", va="center",
                color="white" if abs(val) > 0.55 else "black",
                fontsize=8,
            )
    ax.set_title(title)
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="correlation")
    fig.tight_layout()
    if outfile:
        fig.savefig(outfile, dpi=130)
    return fig, ax
