"""UPST Intelligence Platform - Valuation Routes"""
from fastapi import APIRouter
from datetime import datetime
import logging
from app.adapters.yfinance_adapter import YFinanceAdapter
from app.services.valuation_engine import ValuationEngine
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

_yf = YFinanceAdapter(settings.TICKER)
_val = ValuationEngine()


@router.get("/scenarios")
async def get_valuation_scenarios():
    """Bull/base/bear valuation scenarios."""
    fundamentals = _yf.get_fundamentals_summary()
    spot = fundamentals.get("price", 50)
    return _val.compute_valuation_scenarios(fundamentals, spot)


@router.get("/peers")
async def get_peer_multiples():
    """Peer valuation comparison."""
    fundamentals = _yf.get_fundamentals_summary()
    ev_rev = fundamentals.get("ev_revenue", 5.0)
    ps = fundamentals.get("ps_ratio", 5.0)
    return {
        "peers": _val.get_peer_comparison(ev_rev, ps),
        "upst_ev_revenue": ev_rev,
        "upst_ps": ps,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/rates-sensitivity")
async def get_rates_sensitivity():
    """UPST valuation sensitivity to rate changes."""
    fundamentals = _yf.get_fundamentals_summary()
    spot = fundamentals.get("price", 50)
    return {
        "scenarios": _val.compute_rates_sensitivity(spot),
        "spot": spot,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/origination-history")
async def get_origination_history():
    """Full origination history and trend analysis."""
    return _val.get_origination_data()
