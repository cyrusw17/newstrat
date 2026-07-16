"""Broker cost models for realistic net-of-cost backtesting.

Focus: **OANDA** retail FX pricing. Two account types are modelled:

* **spread-only** (standard account): you pay the bid/ask spread, no separate
  commission.
* **core** (a.k.a. "core pricing + commission"): a tighter raw spread plus a
  commission of roughly USD 50 per USD 1,000,000 traded, per side.

Costs are expressed in **basis points per side of turnover**, matching the
convention used by :class:`newstrat.backtest.engine.Backtester` (which charges
``cost_bps`` on the absolute change in position). Because a position is opened
on one side of the spread and closed on the other, a full round-trip is charged
twice — so ``cost_bps`` here is the *half-spread* (one side) plus per-side
commission.
"""
from __future__ import annotations

# Pip size: the value of one pip in quote-currency terms.
# JPY-quoted pairs use 0.01; virtually everything else uses 0.0001.
_JPY_PIP = 0.01
_STD_PIP = 0.0001

# Typical OANDA *average* spreads (pips) for major pairs, spread-only account.
# Deliberately conservative (a touch wide) so backtests don't flatter costs.
OANDA_TYPICAL_SPREAD_PIPS = {
    "EURUSD": 1.2,
    "GBPUSD": 1.6,
    "USDJPY": 1.3,
    "AUDUSD": 1.4,
    "USDCHF": 1.8,
    "USDCAD": 1.9,
    "NZDUSD": 1.8,
    "EURGBP": 1.5,
    "EURJPY": 1.7,
    "GBPJPY": 2.5,
}

# Reference price used only if the caller does not supply a live/median price.
_REFERENCE_PRICE = {
    "EURUSD": 1.10, "GBPUSD": 1.27, "USDJPY": 145.0, "AUDUSD": 0.66,
    "USDCHF": 0.90, "USDCAD": 1.35, "NZDUSD": 0.60, "EURGBP": 0.85,
    "EURJPY": 160.0, "GBPJPY": 185.0,
}

# OANDA core-pricing commission: ~USD 50 per USD 1,000,000, per side.
# 50 / 1_000_000 = 5e-5 of notional = 0.5 bps per side.
CORE_COMMISSION_BPS_PER_SIDE = 0.5

# Typical **half-spread per side, in bps** for non-FX CFDs (commodities and
# crypto). These are deliberately conservative (retail-wide) so backtests do not
# flatter costs — crypto in particular carries a heavy spread that punishes
# high-turnover mean reversion. Keyed by the root symbol (see ``_nonfx_root``).
NONFX_HALF_SPREAD_BPS = {
    # Commodities (futures / CFDs)
    "GC": 0.5,   # gold
    "SI": 2.0,   # silver
    "CL": 2.5,   # WTI crude
    "BZ": 2.5,   # Brent crude
    "HG": 3.0,   # copper
    "NG": 5.0,   # natural gas
    "PL": 2.5,   # platinum
    # Crypto (CFDs) - wide spreads
    "BTC": 8.0,
    "ETH": 12.0,
    "SOL": 20.0,
    "XRP": 20.0,
    "LTC": 20.0,
    "DOGE": 25.0,
}


def _nonfx_root(symbol: str) -> str:
    """Root symbol for a commodity/crypto ticker: 'GC=F'->'GC', 'BTC-USD'->'BTC'."""
    s = symbol.upper().strip()
    if s.endswith("=F"):
        s = s[:-2]
    if s.endswith("-USD"):
        s = s[:-4]
    return s


def nonfx_cost_bps(symbol: str, account: str = "spread_only") -> float:
    """Per-side transaction cost (bps) for a commodity/crypto CFD.

    Unlike FX these are quoted directly as a half-spread in bps (no pip
    conversion). Falls back to a wide 5 bps for unknown symbols. ``account`` is
    accepted for API symmetry; CFDs here are modelled as spread-only.
    """
    return NONFX_HALF_SPREAD_BPS.get(_nonfx_root(symbol), 5.0)


def normalize_pair(symbol: str) -> str:
    """Normalize a ticker like ``'EURUSD=X'`` or ``'eur/usd'`` to ``'EURUSD'``."""
    s = symbol.upper().replace("=X", "").replace("/", "").replace("_", "").replace(" ", "")
    return s


def pip_size(pair: str) -> float:
    """Pip size for a pair (0.01 for JPY quote, else 0.0001)."""
    return _JPY_PIP if normalize_pair(pair).endswith("JPY") else _STD_PIP


def spread_pips(pair: str) -> float:
    """Typical OANDA spread in pips for ``pair`` (falls back to 2.0)."""
    return OANDA_TYPICAL_SPREAD_PIPS.get(normalize_pair(pair), 2.0)


def full_spread_bps(pair: str, price: float | None = None) -> float:
    """Full bid/ask spread expressed in basis points of price."""
    pair = normalize_pair(pair)
    px = price if price and price > 0 else _REFERENCE_PRICE.get(pair, 1.0)
    return spread_pips(pair) * pip_size(pair) / px * 1e4


def oanda_cost_bps(
    pair: str,
    price: float | None = None,
    account: str = "spread_only",
) -> float:
    """Per-side transaction cost in bps for ``pair`` on OANDA.

    This is the number to pass as ``Backtester(cost_bps=...)``. It equals the
    half-spread (one side) plus, for ``account="core"``, the per-side
    commission. ``price`` should be a representative (e.g. median) close so the
    pip→bps conversion is accurate.
    """
    account = account.lower()
    half_spread = full_spread_bps(pair, price) / 2.0
    if account in ("core", "core_pricing", "commission"):
        # Core pricing ~halves the raw spread but adds commission.
        return half_spread * 0.5 + CORE_COMMISSION_BPS_PER_SIDE
    if account in ("spread_only", "standard", "spread"):
        return half_spread
    raise ValueError(f"unknown account type: {account!r}")
