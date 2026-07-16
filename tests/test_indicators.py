import numpy as np
import pandas as pd

from newstrat import indicators as ind


def _series():
    return pd.Series(np.arange(1, 51, dtype=float))


def test_sma_matches_manual():
    s = _series()
    out = ind.sma(s, 3)
    assert np.isnan(out.iloc[0]) and np.isnan(out.iloc[1])
    assert out.iloc[2] == (1 + 2 + 3) / 3
    assert out.iloc[-1] == (48 + 49 + 50) / 3


def test_ema_is_finite_after_warmup():
    out = ind.ema(_series(), 5)
    assert out.iloc[:4].isna().all()
    assert np.isfinite(out.iloc[-1])


def test_rsi_all_up_is_100():
    # Monotonically increasing series -> RSI should saturate at 100.
    out = ind.rsi(_series(), 14)
    assert out.dropna().iloc[-1] == 100.0


def test_rsi_bounds():
    rng = np.random.default_rng(0)
    s = pd.Series(100 + np.cumsum(rng.normal(size=300)))
    out = ind.rsi(s, 14).dropna()
    assert (out >= 0).all() and (out <= 100).all()


def test_bollinger_ordering():
    rng = np.random.default_rng(1)
    s = pd.Series(100 + np.cumsum(rng.normal(size=200)))
    bb = ind.bollinger_bands(s, 20, 2).dropna()
    assert (bb["upper"] >= bb["mid"]).all()
    assert (bb["mid"] >= bb["lower"]).all()


def test_macd_hist_is_difference():
    rng = np.random.default_rng(2)
    s = pd.Series(100 + np.cumsum(rng.normal(size=200)))
    m = ind.macd(s).dropna()
    assert np.allclose(m["hist"], m["macd"] - m["signal"])
