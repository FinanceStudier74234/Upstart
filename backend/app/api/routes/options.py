"""
UPST Intelligence Platform - Options Routes
Full options chain, analytics, trade recommendations
"""
from fastapi import APIRouter, Query
from typing import Optional, Dict, Any
from datetime import datetime
import logging

from app.adapters.yfinance_adapter import YFinanceAdapter
from app.services.options_engine import OptionsEngine
from app.services.technical_engine import TechnicalEngine
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

_yf = YFinanceAdapter(settings.TICKER)
_options_engine = OptionsEngine()
_tech = TechnicalEngine()

_cache: Dict[str, Any] = {}
_cache_ts: Dict[str, datetime] = {}


def _is_fresh(key: str, ttl: int = 60) -> bool:
    if key in _cache_ts:
        return (datetime.utcnow() - _cache_ts[key]).seconds < ttl
    return False


@router.get("/chain")
async def get_options_chain(
    expiration: Optional[str] = Query(None, description="Specific expiration date YYYY-MM-DD"),
):
    """Full options chain with all expirations or specific expiration."""
    cache_key = f"chain_{expiration or 'all'}"
    if _is_fresh(cache_key, 60):
        return _cache[cache_key]

    data = _yf.get_options_chain(expiration)
    _cache[cache_key] = data
    _cache_ts[cache_key] = datetime.utcnow()
    return data


@router.get("/analysis")
async def get_options_analysis():
    """
    Complete options intelligence analysis:
    - Put/call ratios
    - Max pain
    - IV metrics
    - Unusual activity
    - Gamma exposure
    - Trade recommendations
    """
    cache_key = "options_analysis"
    if _is_fresh(cache_key, 90):
        return _cache[cache_key]

    # Get live quote for spot price
    quote = _yf.get_live_quote()
    spot = quote.get("price", 50)

    # Get options chain
    options_data = _yf.get_options_chain()

    # Get technical for trend context
    daily_df = _yf.get_historical("6mo", "1d")
    trend_regime = "sideways"
    if not daily_df.empty:
        tech = _tech.compute_full_snapshot(daily_df, "1d")
        trend_regime = tech.get("trend_regime", "sideways")

    # Full analysis
    analysis = _options_engine.compute_full_snapshot(options_data, spot, trend_regime)
    _cache[cache_key] = analysis
    _cache_ts[cache_key] = datetime.utcnow()
    return analysis


@router.get("/max-pain")
async def get_max_pain():
    """Max pain analysis across expirations."""
    options_data = _yf.get_options_chain()
    quote = _yf.get_live_quote()
    spot = quote.get("price", 50)

    calls = options_data.get("calls", [])
    puts = options_data.get("puts", [])

    # Compute max pain by expiration
    expirations = options_data.get("expirations", [])
    max_pain_by_exp = {}

    for exp in expirations[:6]:
        exp_calls = [c for c in calls if c.get("expiration") == exp]
        exp_puts = [p for p in puts if p.get("expiration") == exp]

        if exp_calls or exp_puts:
            mp = _options_engine.compute_max_pain(exp_calls, exp_puts)
            mp_strike = mp.get("max_pain")
            if mp_strike:
                max_pain_by_exp[exp] = {
                    "max_pain": mp_strike,
                    "distance_pct": round((mp_strike - spot) / spot * 100, 2),
                    "call_count": len(exp_calls),
                    "put_count": len(exp_puts),
                }

    return {
        "spot": spot,
        "max_pain_by_expiration": max_pain_by_exp,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/unusual-activity")
async def get_unusual_activity():
    """Detect unusual options activity."""
    options_data = _yf.get_options_chain()
    quote = _yf.get_live_quote()
    spot = quote.get("price", 50)

    calls = options_data.get("calls", [])
    puts = options_data.get("puts", [])

    unusual = _options_engine.detect_unusual_activity(calls, puts, spot)
    return {
        "unusual_activity": unusual,
        "count": len(unusual),
        "bullish_count": sum(1 for u in unusual if u.get("signal") == "bullish"),
        "bearish_count": sum(1 for u in unusual if u.get("signal") == "bearish"),
        "spot": spot,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/iv-surface")
async def get_iv_surface():
    """IV surface data by strike and expiration."""
    options_data = _yf.get_options_chain()
    quote = _yf.get_live_quote()
    spot = quote.get("price", 50)

    calls = options_data.get("calls", [])
    puts = options_data.get("puts", [])
    expirations = options_data.get("expirations", [])

    # Build IV surface
    surface = []
    for exp in expirations[:8]:
        exp_calls = [c for c in calls if c.get("expiration") == exp]
        exp_puts = [p for p in puts if p.get("expiration") == exp]

        for contract in exp_calls + exp_puts:
            strike = contract.get("strike", 0)
            iv = (contract.get("impliedVolatility", 0) or 0) * 100
            if strike and 0 < iv < 500:
                moneyness = (strike - spot) / spot * 100
                surface.append({
                    "expiration": exp,
                    "strike": strike,
                    "moneyness_pct": round(moneyness, 2),
                    "iv_pct": round(iv, 2),
                    "type": contract.get("type", "call"),
                    "oi": contract.get("openInterest", 0),
                })

    return {
        "surface": surface,
        "spot": spot,
        "expirations": expirations[:8],
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/oi-heatmap")
async def get_oi_heatmap():
    """Open interest heatmap by strike."""
    options_data = _yf.get_options_chain()
    quote = _yf.get_live_quote()
    spot = quote.get("price", 50)

    calls = options_data.get("calls", [])
    puts = options_data.get("puts", [])

    heatmap = _options_engine._build_oi_heatmap(calls, puts, spot)
    return {
        "heatmap": heatmap,
        "spot": spot,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/trade-ideas")
async def get_trade_ideas():
    """Specific options trade recommendations."""
    options_data = _yf.get_options_chain()
    quote = _yf.get_live_quote()
    spot = quote.get("price", 50)

    daily_df = _yf.get_historical("6mo", "1d")
    trend_regime = "sideways"
    if not daily_df.empty:
        tech = _tech.compute_full_snapshot(daily_df, "1d")
        trend_regime = tech.get("trend_regime", "sideways")

    calls = options_data.get("calls", [])
    puts = options_data.get("puts", [])

    trades = _options_engine.generate_options_trades(calls, puts, spot, trend_regime)
    return {
        "spot": spot,
        "trend_regime": trend_regime,
        "trades": trades,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/expected-move")
async def get_expected_move():
    """Calculate expected move from IV."""
    options_data = _yf.get_options_chain()
    quote = _yf.get_live_quote()
    spot = quote.get("price", 50)

    calls = options_data.get("calls", [])
    puts = options_data.get("puts", [])

    iv_metrics = _options_engine.compute_iv_metrics(calls, puts, spot)

    return {
        "spot": spot,
        "expected_move_1w": iv_metrics.get("expected_move_1w"),
        "expected_move_1w_pct": iv_metrics.get("expected_move_1w_pct"),
        "expected_move_1m": iv_metrics.get("expected_move_1m"),
        "expected_move_1m_pct": iv_metrics.get("expected_move_1m_pct"),
        "avg_iv": iv_metrics.get("avg_iv"),
        "iv_rank": iv_metrics.get("iv_rank"),
        "premium_signal": iv_metrics.get("premium_signal"),
        "timestamp": datetime.utcnow().isoformat(),
    }
