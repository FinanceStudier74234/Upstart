"""UPST Intelligence Platform - Intelligence Scores Routes"""
from fastapi import APIRouter
from datetime import datetime
import logging
from typing import Dict, Any

from app.adapters.yfinance_adapter import YFinanceAdapter
from app.adapters.fred_adapter import FREDAdapter
from app.adapters.sec_edgar_adapter import SECEdgarAdapter
from app.services.scoring_engine import ScoringEngine
from app.services.technical_engine import TechnicalEngine
from app.services.options_engine import OptionsEngine
from app.services.funding_engine import FundingEngine
from app.services.valuation_engine import ValuationEngine
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

_yf = YFinanceAdapter(settings.TICKER)
_fred = FREDAdapter(api_key=settings.FRED_API_KEY)
_sec = SECEdgarAdapter()
_scoring = ScoringEngine()
_tech = TechnicalEngine()
_options_eng = OptionsEngine()
_funding_eng = FundingEngine(sec_adapter=_sec)
_val_eng = ValuationEngine()

_cache: Dict[str, Any] = {}
_cache_ts: Dict[str, datetime] = {}


def _is_fresh(key: str, ttl: int = 60) -> bool:
    if key in _cache_ts:
        return (datetime.utcnow() - _cache_ts[key]).seconds < ttl
    return False


async def _compute_all_scores() -> Dict[str, Any]:
    """Compute all 8 intelligence scores."""
    cache_key = "all_scores"
    if _is_fresh(cache_key, 60):
        return _cache[cache_key]

    # Gather data
    quote = _yf.get_live_quote()
    spot = quote.get("price", 50)
    fundamentals = _yf.get_fundamentals_summary()
    macro_data = _fred.get_macro_data()

    # Technical
    daily_df = _yf.get_historical("1y", "1d")
    tech_score = 50
    if not daily_df.empty:
        tech_snapshot = _tech.compute_full_snapshot(daily_df, "1d")
        tech_score = tech_snapshot.get("technical_score", 50)

    # Options
    options_data = _yf.get_options_chain()
    options_snapshot = _options_eng.compute_full_snapshot(options_data, spot)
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

    data_bundle = {
        "funding": funding_data,
        "origination": origination_data,
        "macro": macro_data,
        "fundamentals": fundamentals,
        "options_score": options_score,
        "technical_score": tech_score,
    }

    result = _scoring.compute_all_scores(data_bundle)
    _cache[cache_key] = result
    _cache_ts[cache_key] = datetime.utcnow()
    return result


@router.get("/all")
async def get_all_scores():
    """All 8 intelligence scores with detailed breakdowns."""
    return await _compute_all_scores()


@router.get("/composite")
async def get_composite_score():
    """Composite opportunity score and recommendation."""
    scores = await _compute_all_scores()
    return {
        "composite": scores.get("composite"),
        "scores": scores.get("scores"),
        "weights": scores.get("weights"),
        "timestamp": datetime.get("timestamp", datetime.utcnow().isoformat()) if hasattr(scores, 'get') else datetime.utcnow().isoformat(),
    }


@router.get("/funding")
async def get_funding_score():
    """Funding Strength Score with breakdown."""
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
    return _scoring.compute_funding_strength(funding_data)


@router.get("/technical")
async def get_technical_score():
    """Technical Strength Score."""
    daily_df = _yf.get_historical("1y", "1d")
    if daily_df.empty:
        return {"score": 50, "error": "No data"}
    snapshot = _tech.compute_full_snapshot(daily_df, "1d")
    return {
        "score": snapshot.get("technical_score", 50),
        "trend_regime": snapshot.get("trend_regime"),
        "rsi": snapshot.get("rsi_14"),
        "macd_bullish": snapshot.get("macd_bullish"),
    }


@router.get("/valuation")
async def get_valuation_score():
    """Valuation Attractiveness Score."""
    fundamentals = _yf.get_fundamentals_summary()
    return _scoring.compute_valuation_attractiveness(fundamentals)


@router.get("/explanation")
async def get_score_explanation():
    """Detailed explanation of how each score is computed."""
    return {
        "scoring_methodology": {
            "funding_strength": {
                "description": "Measures quality and quantity of UPST's funding ecosystem",
                "components": {
                    "total_committed_funding": {"weight": "25%", "metric": "Total $ committed by partners"},
                    "months_of_coverage": {"weight": "20%", "metric": "Funding / annualized origination run rate"},
                    "diversification": {"weight": "20%", "metric": "Number of active partners (inverse HHI)"},
                    "expiry_risk": {"weight": "20%", "metric": "% of funding expiring in 90 days"},
                    "forward_flow_quality": {"weight": "15%", "metric": "% of funding in committed forward flow"},
                },
                "range": "0-100",
                "higher_is_better": True,
            },
            "origination_momentum": {
                "description": "Tracks loan origination volume trend and acceleration",
                "components": {
                    "yoy_growth": {"weight": "30%", "metric": "Year-over-year origination % change"},
                    "qoq_trend": {"weight": "25%", "metric": "Quarter-over-quarter % change"},
                    "acceleration": {"weight": "25%", "metric": "Is growth rate increasing?"},
                    "volume_level": {"weight": "20%", "metric": "Absolute quarterly volume vs historical"},
                },
                "range": "0-100",
                "higher_is_better": True,
            },
            "macro_pressure": {
                "description": "Measures how favorable macro conditions are for UPST (higher = more favorable)",
                "components": {
                    "rate_environment": {"weight": "35%", "metric": "Fed Funds rate level (lower = better for UPST)"},
                    "consumer_health": {"weight": "25%", "metric": "Unemployment rate (lower = better)"},
                    "yield_curve": {"weight": "20%", "metric": "10Y-2Y spread (steeper = better for lending)"},
                    "financial_stress": {"weight": "20%", "metric": "FSI index (lower = better)"},
                },
                "range": "0-100",
                "higher_is_better": True,
            },
            "credit_stress": {
                "description": "Measures credit market health (higher = less stress = better for UPST)",
                "components": {
                    "hy_spread": {"weight": "30%", "metric": "High-yield spread (lower bps = better)"},
                    "delinquency": {"weight": "30%", "metric": "Consumer loan delinquency rate"},
                    "credit_stress_level": {"weight": "25%", "metric": "Composite credit stress classification"},
                    "market_stress": {"weight": "15%", "metric": "Financial Stress Index"},
                },
                "range": "0-100",
                "higher_is_better": True,
            },
            "valuation_attractiveness": {
                "description": "How attractive UPST's valuation is relative to growth and peers",
                "components": {
                    "ev_revenue": {"weight": "30%", "metric": "EV/Revenue multiple (lower = more attractive)"},
                    "price_sales": {"weight": "25%", "metric": "P/S ratio"},
                    "revenue_growth": {"weight": "25%", "metric": "TTM revenue growth rate"},
                    "analyst_target": {"weight": "20%", "metric": "Upside to analyst consensus target"},
                },
                "range": "0-100",
                "higher_is_better": True,
            },
            "options_sentiment": {
                "description": "Measures options market positioning and flow bias",
                "components": {
                    "put_call_ratio": {"weight": "30%", "metric": "P/C ratio by volume (lower = bullish)"},
                    "unusual_activity": {"weight": "25%", "metric": "Net bullish vs bearish unusual activity"},
                    "gamma_exposure": {"weight": "15%", "metric": "Dealer GEX positioning"},
                    "flow_bias": {"weight": "30%", "metric": "Institutional options flow direction"},
                },
                "range": "0-100",
                "higher_is_better": True,
            },
            "technical_strength": {
                "description": "Technical price action strength",
                "components": {
                    "ma_alignment": {"weight": "35%", "metric": "Price vs SMA20/50/200 alignment"},
                    "rsi": {"weight": "20%", "metric": "RSI position (50-70 = ideal)"},
                    "macd": {"weight": "20%", "metric": "MACD signal and histogram"},
                    "bollinger_bands": {"weight": "15%", "metric": "Price vs Bollinger Bands"},
                    "volume": {"weight": "10%", "metric": "Volume confirmation ratio"},
                },
                "range": "0-100",
                "higher_is_better": True,
            },
            "composite_opportunity": {
                "description": "Weighted composite of all 7 scores",
                "weights": {
                    "funding_strength": "20%",
                    "origination_momentum": "15%",
                    "macro_pressure": "12%",
                    "credit_stress": "10%",
                    "valuation_attractiveness": "15%",
                    "options_sentiment": "12%",
                    "technical_strength": "16%",
                },
                "range": "0-100",
                "thresholds": {
                    "75+": "Strong Buy",
                    "65-74": "Buy",
                    "55-64": "Buy on Pullback",
                    "45-54": "Hold",
                    "35-44": "Reduce",
                    "25-34": "Sell",
                    "<25": "Avoid",
                },
            },
        }
    }
