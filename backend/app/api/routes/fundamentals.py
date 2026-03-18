"""UPST Intelligence Platform - Fundamentals Routes"""
from fastapi import APIRouter
from datetime import datetime
import logging
from app.adapters.yfinance_adapter import YFinanceAdapter
from app.adapters.sec_edgar_adapter import SECEdgarAdapter
from app.services.valuation_engine import ValuationEngine, UPST_REVENUE_HISTORY, UPST_ORIGINATION_HISTORY
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

_yf = YFinanceAdapter(settings.TICKER)
_sec = SECEdgarAdapter()
_val_engine = ValuationEngine()


@router.get("/summary")
async def get_fundamentals_summary():
    """Core fundamentals from yfinance + SEC data."""
    yf_data = _yf.get_fundamentals_summary()
    sec_metrics = _sec.extract_financial_metrics()
    return {
        "yfinance": yf_data,
        "sec_xbrl": sec_metrics,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/earnings")
async def get_earnings():
    """Quarterly earnings history."""
    earnings = _yf.get_earnings()
    return {
        "data": earnings,
        "revenue_history": UPST_REVENUE_HISTORY,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/origination")
async def get_origination():
    """UPST loan origination history and trends."""
    return _val_engine.get_origination_data()


@router.get("/sec-filings")
async def get_sec_filings():
    """Recent SEC filings."""
    filings = _sec.get_recent_filings()
    events = _sec.get_recent_8k_events()
    return {
        "recent_filings": filings,
        "key_events": events,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/revenue-history")
async def get_revenue_history():
    """UPST quarterly revenue history."""
    return {
        "revenue_history": UPST_REVENUE_HISTORY,
        "origination_history": UPST_ORIGINATION_HISTORY,
        "timestamp": datetime.utcnow().isoformat(),
    }
