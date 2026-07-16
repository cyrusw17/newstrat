"""Vectorized technical indicators.

All functions take and return :class:`pandas.Series`/:class:`pandas.DataFrame`
objects and are free of look-ahead bias (they only use data up to and
including the current bar).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def sma(series: pd.Series, window: int) -> pd.Series:
    """Simple moving average."""
    return series.rolling(window=window, min_periods=window).mean()


def ema(series: pd.Series, span: int) -> pd.Series:
    """Exponential moving average."""
    return series.ewm(span=span, adjust=False, min_periods=span).mean()


def rolling_std(series: pd.Series, window: int) -> pd.Series:
    """Rolling standard deviation (sample)."""
    return series.rolling(window=window, min_periods=window).std(ddof=1)


def bollinger_bands(
    series: pd.Series, window: int = 20, num_std: float = 2.0
) -> pd.DataFrame:
    """Bollinger Bands: middle (SMA), upper and lower bands."""
    mid = sma(series, window)
    sd = rolling_std(series, window)
    upper = mid + num_std * sd
    lower = mid - num_std * sd
    return pd.DataFrame({"mid": mid, "upper": upper, "lower": lower})


def rsi(series: pd.Series, window: int = 14) -> pd.Series:
    """Wilder's Relative Strength Index (0-100)."""
    delta = series.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    # Wilder's smoothing is an EMA with alpha = 1/window.
    avg_gain = gain.ewm(alpha=1.0 / window, adjust=False, min_periods=window).mean()
    avg_loss = loss.ewm(alpha=1.0 / window, adjust=False, min_periods=window).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    out = 100.0 - (100.0 / (1.0 + rs))
    # When avg_loss == 0 the asset only went up -> RSI = 100.
    out = out.where(avg_loss != 0.0, 100.0)
    return out


def macd(
    series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9
) -> pd.DataFrame:
    """Moving Average Convergence Divergence."""
    macd_line = ema(series, fast) - ema(series, slow)
    signal_line = macd_line.ewm(span=signal, adjust=False, min_periods=signal).mean()
    hist = macd_line - signal_line
    return pd.DataFrame({"macd": macd_line, "signal": signal_line, "hist": hist})


def zscore(series: pd.Series, window: int = 20) -> pd.Series:
    """Rolling z-score of a series."""
    mean = sma(series, window)
    sd = rolling_std(series, window)
    return (series - mean) / sd


def efficiency_ratio(series: pd.Series, window: int = 20) -> pd.Series:
    """Kaufman's Efficiency Ratio in [0, 1].

    ER = |net change over ``window``| / (sum of absolute bar-to-bar changes).
    Near 1 => a clean, directional trend; near 0 => choppy / range-bound. A
    classic regime gauge: mean-reversion wants low ER, trend wants high ER.
    """
    net = series.diff(window).abs()
    vol = series.diff().abs().rolling(window=window, min_periods=window).sum()
    return (net / vol.replace(0.0, np.nan)).clip(0.0, 1.0)


def true_range(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    """True range used by ATR."""
    prev_close = close.shift(1)
    ranges = pd.concat(
        [(high - low), (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    )
    return ranges.max(axis=1)


def atr(
    high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14
) -> pd.Series:
    """Average True Range (Wilder smoothing)."""
    tr = true_range(high, low, close)
    return tr.ewm(alpha=1.0 / window, adjust=False, min_periods=window).mean()


def donchian_channel(
    high: pd.Series, low: pd.Series, window: int = 20
) -> pd.DataFrame:
    """Donchian channel: rolling highest-high and lowest-low."""
    upper = high.rolling(window=window, min_periods=window).max()
    lower = low.rolling(window=window, min_periods=window).min()
    return pd.DataFrame({"upper": upper, "lower": lower})
