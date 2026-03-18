"""UPST Intelligence Platform - Funding Routes"""
from fastapi import APIRouter
from datetime import datetime
import logging
from app.adapters.sec_edgar_adapter import SECEdgarAdapter
from app.services.funding_engine import FundingEngine

router = APIRouter()
logger = logging.getLogger(__name__)

_sec = SECEdgarAdapter()
_funding_engine = FundingEngine(sec_adapter=_sec)


@router.get("/snapshot")
async def get_funding_snapshot():
    """Complete funding snapshot."""
    agreements = _sec.get_upst_known_funding_data()
    snapshot = _funding_engine.compute_funding_snapshot(agreements, quarterly_origination_m=1770)
    stress = _funding_engine.compute_funding_stress_indicators(snapshot)
    timeline = _funding_engine.get_funding_timeline(agreements)
    coverage = _funding_engine.estimate_origination_coverage(snapshot)

    return {
        "snapshot": snapshot,
        "stress": stress,
        "timeline": timeline,
        "coverage_scenarios": coverage,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/agreements")
async def get_funding_agreements():
    """All known funding agreements with details."""
    return {
        "agreements": _sec.get_upst_known_funding_data(),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/timeline")
async def get_funding_timeline():
    """Timeline of funding events."""
    agreements = _sec.get_upst_known_funding_data()
    return {
        "timeline": _funding_engine.get_funding_timeline(agreements),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/coverage-simulator")
async def get_coverage_simulator():
    """Origination coverage under different growth scenarios."""
    agreements = _sec.get_upst_known_funding_data()
    snapshot = _funding_engine.compute_funding_snapshot(agreements, quarterly_origination_m=1770)
    coverage = _funding_engine.estimate_origination_coverage(snapshot)
    return {
        "coverage_analysis": coverage,
        "timestamp": datetime.utcnow().isoformat(),
    }
