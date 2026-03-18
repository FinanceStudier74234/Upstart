"""UPST Intelligence Platform - Macro Routes"""
from fastapi import APIRouter
from datetime import datetime
import logging
from app.adapters.fred_adapter import FREDAdapter
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

_fred = FREDAdapter(api_key=settings.FRED_API_KEY)


@router.get("/snapshot")
async def get_macro_snapshot():
    """Current macroeconomic conditions snapshot."""
    return _fred.get_macro_data()


@router.get("/rates")
async def get_rates():
    """Interest rate data."""
    macro = _fred.get_macro_data()
    indicators = macro.get("indicators", {})
    return {
        "fed_funds": indicators.get("FEDFUNDS", {}).get("value"),
        "dgs2": indicators.get("DGS2", {}).get("value"),
        "dgs10": indicators.get("DGS10", {}).get("value"),
        "yield_curve": macro.get("derived", {}).get("yield_curve_slope"),
        "rate_environment": macro.get("derived", {}).get("rate_environment"),
        "real_rate": macro.get("derived", {}).get("real_rate"),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/credit")
async def get_credit_conditions():
    """Credit market conditions."""
    macro = _fred.get_macro_data()
    indicators = macro.get("indicators", {})
    return {
        "hy_spread": indicators.get("BAMLH0A0HYM2", {}).get("value"),
        "consumer_delinquency": indicators.get("DPSACBW027SBOG", {}).get("value"),
        "financial_stress": indicators.get("STLFSI4", {}).get("value"),
        "credit_stress_level": macro.get("derived", {}).get("credit_stress_level"),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/consumer")
async def get_consumer_data():
    """Consumer health indicators."""
    macro = _fred.get_macro_data()
    indicators = macro.get("indicators", {})
    return {
        "unemployment": indicators.get("UNRATE", {}).get("value"),
        "cpi": indicators.get("CPIAUCSL", {}).get("value"),
        "consumer_sentiment": indicators.get("UMCSENT", {}).get("value"),
        "consumer_health": macro.get("derived", {}).get("consumer_health"),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/upst-impact")
async def get_macro_upst_impact():
    """Analysis of how macro conditions affect UPST specifically."""
    macro = _fred.get_macro_data()
    indicators = macro.get("indicators", {})
    derived = macro.get("derived", {})

    rate_env = derived.get("rate_environment", "unknown")
    credit_stress = derived.get("credit_stress_level", "unknown")
    consumer_health = derived.get("consumer_health", "unknown")

    impacts = []
    overall_impact = "neutral"

    # Rate impact
    if rate_env == "very_high_rates":
        impacts.append({
            "factor": "Interest Rates",
            "direction": "negative",
            "severity": "high",
            "mechanism": "High rates increase ABS investor yield requirements → higher cost of funds → reduced origination economics",
        })
        overall_impact = "negative"
    elif rate_env == "low_rates":
        impacts.append({
            "factor": "Interest Rates",
            "direction": "positive",
            "severity": "high",
            "mechanism": "Low rates → cheap ABS funding → high origination volume → revenue growth",
        })
        overall_impact = "positive"
    elif rate_env == "elevated_rates":
        impacts.append({
            "factor": "Interest Rates",
            "direction": "mildly_negative",
            "severity": "medium",
            "mechanism": "Elevated rates compress UPST's funding advantage but easing expected",
        })

    # Credit impact
    if credit_stress in ["elevated", "severe"]:
        impacts.append({
            "factor": "Credit Conditions",
            "direction": "negative",
            "severity": "high" if credit_stress == "severe" else "medium",
            "mechanism": "Wide HY spreads → expensive ABS funding → funding partners reduce commitments",
        })
    else:
        impacts.append({
            "factor": "Credit Conditions",
            "direction": "positive",
            "severity": "medium",
            "mechanism": "Healthy credit markets → attractive ABS economics → strong institutional demand",
        })

    # Consumer impact
    if consumer_health in ["strong", "moderate"]:
        impacts.append({
            "factor": "Consumer Health",
            "direction": "positive",
            "severity": "medium",
            "mechanism": "Employed consumers → strong loan demand + lower default rates → UPST model outperforms",
        })
    elif consumer_health in ["weakening", "weak"]:
        impacts.append({
            "factor": "Consumer Health",
            "direction": "negative",
            "severity": "high",
            "mechanism": "Rising unemployment → rising defaults → UPST model underperforms → funding partners reduce exposure",
        })

    return {
        "overall_macro_impact": overall_impact,
        "rate_environment": rate_env,
        "credit_stress": credit_stress,
        "consumer_health": consumer_health,
        "factor_analysis": impacts,
        "summary": f"Macro is {'tailwind' if overall_impact == 'positive' else 'headwind' if overall_impact == 'negative' else 'neutral'} for UPST at current conditions.",
        "timestamp": datetime.utcnow().isoformat(),
    }
