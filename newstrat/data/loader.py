"""Market data loaders.

Three sources are supported, tried in this order by :func:`load_prices` when
``source="auto"``:

1. **Stooq** (via ``pandas_datareader``) - free daily OHLCV, no API key.
2. **Yahoo Finance** (via ``yfinance``) - fallback, occasionally rate-limited.
3. **Synthetic** - a deterministic geometric-Brownian-motion generator so that
   research and tests are fully reproducible offline.

Every loader returns a tidy OHLCV :class:`pandas.DataFrame` indexed by a
timezone-naive :class:`~pandas.DatetimeIndex` with columns
``["open", "high", "low", "close", "volume"]`` sorted ascending by date.
"""
from __future__ import annotations

import datetime as _dt
from typing import Optional

import numpy as np
import pandas as pd

_COLUMNS = ["open", "high", "low", "close", "volume"]


def _normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce an arbitrary OHLCV frame into the canonical schema."""
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    rename = {"adj close": "adj_close", "adjclose": "adj_close"}
    df = df.rename(columns=rename)
    missing = [c for c in _COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"data is missing required columns: {missing}")
    df = df[_COLUMNS]
    df.index = pd.to_datetime(df.index).tz_localize(None)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df.dropna(how="all")


def load_stooq(
    symbol: str, start: Optional[str] = None, end: Optional[str] = None
) -> pd.DataFrame:
    """Load daily OHLCV from Stooq's public CSV endpoint.

    Stooq expects lowercase, market-suffixed symbols (e.g. ``spy.us``,
    ``aapl.us``). No API key is required.
    """
    import io

    import requests  # imported lazily

    url = f"https://stooq.com/q/d/l/?s={symbol.lower()}&i=d"
    resp = requests.get(url, timeout=30, headers={"User-Agent": "newstrat/0.1"})
    resp.raise_for_status()
    text = resp.text.strip()
    # Stooq returns a plain-text error (e.g. "No data") on a bad symbol.
    if not text or not text.lower().startswith("date"):
        raise ValueError(f"stooq returned no data for {symbol!r}: {text[:80]!r}")

    raw = pd.read_csv(io.StringIO(text), parse_dates=["Date"], index_col="Date")
    df = _normalize(raw)
    if start is not None:
        df = df[df.index >= pd.to_datetime(start)]
    if end is not None:
        df = df[df.index <= pd.to_datetime(end)]
    return df


def load_yahoo(
    symbol: str, start: Optional[str] = None, end: Optional[str] = None
) -> pd.DataFrame:
    """Load daily OHLCV from Yahoo Finance."""
    import yfinance as yf  # imported lazily

    raw = yf.download(
        symbol,
        start=start,
        end=end,
        progress=False,
        auto_adjust=True,
    )
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    return _normalize(raw)


def load_synthetic(
    symbol: str = "SYN",
    start: str = "2015-01-01",
    end: Optional[str] = None,
    seed: int = 42,
    mu: float = 0.08,
    sigma: float = 0.20,
    s0: float = 100.0,
) -> pd.DataFrame:
    """Deterministic geometric Brownian motion OHLCV generator.

    Produces a reproducible price series so strategies and tests do not depend
    on network access. ``mu``/``sigma`` are annualized drift/volatility.
    """
    end = end or _dt.date.today().isoformat()
    dates = pd.bdate_range(start=start, end=end)
    n = len(dates)
    if n == 0:
        raise ValueError("empty date range")

    rng = np.random.default_rng(seed)
    dt = 1.0 / 252.0
    shocks = rng.normal(
        loc=(mu - 0.5 * sigma**2) * dt,
        scale=sigma * np.sqrt(dt),
        size=n,
    )
    close = s0 * np.exp(np.cumsum(shocks))

    # Build a plausible OHLC envelope around the close path.
    open_ = np.empty(n)
    open_[0] = s0
    open_[1:] = close[:-1]
    intraday = np.abs(rng.normal(0.0, sigma * np.sqrt(dt), size=n)) * close
    high = np.maximum(open_, close) + intraday
    low = np.minimum(open_, close) - intraday
    volume = rng.integers(1_000_000, 5_000_000, size=n).astype(float)

    df = pd.DataFrame(
        {
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
            "volume": volume,
        },
        index=dates,
    )
    df.index.name = "Date"
    return _normalize(df)


def load_prices(
    symbol: str,
    start: Optional[str] = None,
    end: Optional[str] = None,
    source: str = "auto",
    seed: int = 42,
) -> pd.DataFrame:
    """Load OHLCV prices for ``symbol``.

    ``source`` may be ``"stooq"``, ``"yahoo"``, ``"synthetic"`` or ``"auto"``
    (try stooq, then yahoo, then synthetic). The synthetic fallback guarantees
    this never raises due to a network problem.
    """
    source = source.lower()
    if source == "stooq":
        return load_stooq(symbol, start, end)
    if source == "yahoo":
        return load_yahoo(symbol, start, end)
    if source == "synthetic":
        return load_synthetic(symbol, start=start or "2015-01-01", end=end, seed=seed)
    if source != "auto":
        raise ValueError(f"unknown source: {source!r}")

    errors = []
    for fn in (load_yahoo, load_stooq):
        try:
            df = fn(symbol, start, end)
            if not df.empty:
                return df
            errors.append(f"{fn.__name__}: empty result")
        except Exception as exc:  # noqa: BLE001 - fall back gracefully
            errors.append(f"{fn.__name__}: {exc}")

    # Final, always-available fallback.
    return load_synthetic(symbol, start=start or "2015-01-01", end=end, seed=seed)
