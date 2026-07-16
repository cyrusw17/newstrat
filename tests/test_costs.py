import pytest

from newstrat import costs


def test_normalize_pair():
    assert costs.normalize_pair("EURUSD=X") == "EURUSD"
    assert costs.normalize_pair("eur/usd") == "EURUSD"
    assert costs.normalize_pair("usd_jpy") == "USDJPY"


def test_pip_size_jpy_vs_standard():
    assert costs.pip_size("USDJPY") == 0.01
    assert costs.pip_size("EURUSD") == 0.0001


def test_full_spread_bps_reasonable():
    # EUR/USD ~1.2 pips at ~1.10 -> ~1.1 bps full spread.
    bps = costs.full_spread_bps("EURUSD", price=1.10)
    assert 0.8 < bps < 1.6


def test_core_account_differs_from_spread_only():
    so = costs.oanda_cost_bps("EURUSD", price=1.10, account="spread_only")
    core = costs.oanda_cost_bps("EURUSD", price=1.10, account="core")
    assert so > 0 and core > 0
    # Core = half the raw half-spread + fixed commission; must include commission.
    assert core >= costs.CORE_COMMISSION_BPS_PER_SIDE


def test_unknown_account_raises():
    with pytest.raises(ValueError):
        costs.oanda_cost_bps("EURUSD", account="bogus")


def test_nonfx_root_and_cost():
    assert costs._nonfx_root("GC=F") == "GC"
    assert costs._nonfx_root("BTC-USD") == "BTC"
    # Crypto CFD spreads are much wider than gold.
    assert costs.nonfx_cost_bps("BTC-USD") > costs.nonfx_cost_bps("GC=F")
    # Unknown symbol falls back to a wide default.
    assert costs.nonfx_cost_bps("ZZZ=F") == 5.0
