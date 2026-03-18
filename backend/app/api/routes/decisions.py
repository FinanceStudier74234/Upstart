"""UPST Intelligence Platform - Trade Decision Routes"""
from fastapi import APIRouter, Query
from datetime import datetime
from typing import Dict, Any
import logging

from app.adapters.yfinance_adapter import YFinanceAdapter
from app.adapters.fred_adapter import FREDAdapter
from app.adapters.sec_edgar_adapter import SECEdgarAdapter
from app.services.decision_engine import DecisionEngine
from app.services.technical_engine import TechnicalEngine
from app.services.options_engine import OptionsEngine
from app.services.scoring_engine import ScoringEngine
from app.services.funding_engine import FundingEngine
from app.services.valuation_engine import ValuationEngine
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

_yf = YFinanceAdapter(settings.TICKER)
_fred = FREDAdapter(api_key=settings.FRED_API_KEY)
_sec = SECEdgarAdapter()
_decision_eng = DecisionEngine()
_tech = TechnicalEngine()
_options_eng = OptionsEngine()
_scoring = ScoringEngine()
_funding_eng = FundingEngine(sec_adapter=_sec)
_val_eng = ValuationEngine()

_cache: Dict[str, Any] = {}
_cache_ts: Dict[str, datetime] = {}


def _is_fresh(key: str, ttl: int = 60) -> bool:
    if key in _cache_ts:
        return (datetime.utcnow() - _cache_ts[key]).seconds < ttl
    return False


async def _get_decision() -> Dict[str, Any]:
    """Build full intelligence bundle and generate decision."""
    cache_key = "decision"
    if _is_fresh(cache_key, 60):
        return _cache[cache_key]

    # Gather all data
    quote = _yf.get_live_quote()
    spot = quote.get("price", 50)
    fundamentals = _yf.get_fundamentals_summary()
    macro_data = _fred.get_macro_data()

    # Technical
    daily_df = _yf.get_historical("1y", "1d")
    tech_snapshot = {}
    tech_score = 50
    if not daily_df.empty:
        tech_snapshot = _tech.compute_full_snapshot(daily_df, "1d")
        tech_score = tech_snapshot.get("technical_score", 50)

    # Options
    options_data = _yf.get_options_chain()
    options_snapshot = _options_eng.compute_full_snapshot(
        options_data, spot, tech_snapshot.get("trend_regime", "sideways")
    )
    options_score = options_snapshot.get("options_score", 50)

    # Funding
    agreements = _sec.get_upst_known_funding_data()
    funding_snapshot = _funding_eng.compute_funding_snapshot(agreements, quarterly_origination_m=1770)
    funding_data = {
        "total_committed_funding_m": funding_snapshot.get("total_committed_funding_m", 0),
        "months_of_coverage": funding_snapshot.get("months_of_coverage", 0),
        "diversification_score": funding_snapshot.get("diversification_score", 50),
        "expiring_90d_pct": funding_snapshot.get("expiring_90d_pct", 20),
        "forward_flow_pct": funding_snapshot.get("forward_flow_pct", 50),
        "active_partner_count": funding_snapshot.get("active_partner_count", 4),
    }

    # Origination
    orig_data = _val_eng.get_origination_data()
    origination_data = {
        "yoy_growth_pct": orig_data.get("yoy_growth_pct", 0),
        "qoq_growth_pct": orig_data.get("qoq_growth_pct", 0),
        "is_accelerating": orig_data.get("is_accelerating", False),
        "latest_quarter_volume_m": orig_data.get("latest_quarter_volume_m", 1500),
        "growth_trend": orig_data.get("growth_trend", "flat"),
    }

    # Compute scores
    scores_data = _scoring.compute_all_scores({
        "funding": funding_data,
        "origination": origination_data,
        "macro": macro_data,
        "fundamentals": fundamentals,
        "options_score": options_score,
        "technical_score": tech_score,
    })

    # Build intelligence bundle
    intelligence = {
        "scores": scores_data.get("scores", {}),
        "composite": scores_data.get("composite", {}),
        "technical": tech_snapshot,
        "options": options_snapshot,
        "fundamentals": fundamentals,
        "macro": macro_data,
        "funding": funding_snapshot,
    }

    # Generate decision
    decision = _decision_eng.generate_decision(intelligence)

    # Add probability forecasts
    decision["probability_forecasts"] = _decision_eng.generate_probability_forecasts(intelligence)

    _cache[cache_key] = decision
    _cache_ts[cache_key] = datetime.utcnow()
    return decision


@router.get("/recommendation")
async def get_recommendation():
    """Current trade recommendation with full rationale."""
    return await _get_decision()


@router.get("/price-levels")
async def get_price_levels():
    """Specific buy/sell/stop price levels."""
    decision = await _get_decision()
    return {
        "price_levels": decision.get("price_levels", {}),
        "action": decision.get("action"),
        "conviction": decision.get("conviction"),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/probability-forecasts")
async def get_probability_forecasts():
    """Bull/base/bear probability scenarios across timeframes."""
    decision = await _get_decision()
    return decision.get("probability_forecasts", {})


@router.get("/options-strategy")
async def get_options_strategy():
    """Specific options trade strategy recommendation."""
    decision = await _get_decision()
    return {
        "directional_action": decision.get("action"),
        "conviction": decision.get("conviction"),
        "options_context": decision.get("options_context", {}),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/special-conditions")
async def get_special_conditions():
    """Check for any special alert conditions."""
    decision = await _get_decision()
    return {
        "conditions": decision.get("special_conditions", []),
        "count": len(decision.get("special_conditions", [])),
        "has_critical": any(c.get("severity") == "high" for c in decision.get("special_conditions", [])),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/target-price-calculator")
async def get_target_price_calculator(
    target_price: float = Query(..., description="Target price to analyze"),
):
    """'What would it take for UPST to reach $X?' calculator."""
    fundamentals = _yf.get_fundamentals_summary()
    spot = fundamentals.get("price", 50)
    revenue_ttm = fundamentals.get("revenue_ttm_m", 600)
    ps_ratio = fundamentals.get("ps_ratio", 5.0)

    return _val_eng.compute_origination_required_for_target(
        target_price=target_price,
        current_price=spot,
        current_revenue_ttm_m=revenue_ttm,
        current_ps=ps_ratio,
    )


@router.get("/rates-simulator")
async def get_rates_simulator(
    rate_change_bps: float = Query(-100, description="Rate change in basis points (negative = cut)"),
):
    """'Rates up/down X bps' impact simulator."""
    fundamentals = _yf.get_fundamentals_summary()
    spot = fundamentals.get("price", 50)
    results = _val_eng.compute_rates_sensitivity(spot, [rate_change_bps])
    return {
        "spot": spot,
        "simulation": results[0] if results else {},
        "full_range": _val_eng.compute_rates_sensitivity(spot),
        "timestamp": datetime.utcnow().isoformat(),
    }
