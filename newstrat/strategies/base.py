"""Base class for trading strategies."""
from __future__ import annotations

import abc

import pandas as pd


class Strategy(abc.ABC):
    """Abstract base strategy.

    Subclasses implement :meth:`generate_signals`, returning a target-position
    :class:`pandas.Series` aligned to the input index, with values in
    ``[-1, 1]`` (``+1`` long, ``0`` flat, ``-1`` short). The backtester is
    responsible for lagging the signal to avoid look-ahead bias.
    """

    #: Human-readable strategy name (overridable per-instance).
    name: str = "Strategy"

    @abc.abstractmethod
    def generate_signals(self, prices: pd.DataFrame) -> pd.Series:
        """Return a target-position series for ``prices`` (an OHLCV frame)."""
        raise NotImplementedError

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"<{self.__class__.__name__} name={self.name!r}>"
