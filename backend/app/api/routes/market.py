"""
UPST Intelligence Platform - Market Data Routes
Provides: live quote, OHLCV, technical analysis, peer comparison, returns
"""
from fastapi import APIRouter, Query
from typing import Optional, Dict, Any
from datetime import datetime
import logging

from app.adapters.yfinance_adapter import YFinanceAdapter
from app.services.technical_engine import TechnicalEngine
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

# Singletons
_yf = YFinanceAdapter(settings.TICKER)
_tech = TechnicalEngine()

_cache: Dict[str, Any] = {}
_cache_ts: Dict[str, datetime] = {}


def _is_fresh(key: str, ttl: int = 30) -> bool:
    if key in _cache_ts:
        return (datetime.utcnow() - _cache_ts[key]).seconds < ttl
    return False


async def _get_market_data() -> Dict[str, Any]:
    """Core market data fetch (used by dashboard and route)."""
    cache_key = "market_data"
    if _is_fresh(cache_key, 20):
        return _cache[cache_key]

    quote = _yf.get_live_quote()
    returns = _yf.get_returns()
    daily_df = _yf.get_historical("1y", "1d")
    short_data = _yf.get_short_data()

    technical = {}
    if not daily_df.empty:
        technical = _tech.compute_full_snapshot(daily_df, "1d")

    result = {
        "quote": quote,
        "returns": returns,
        "technical": technical,
        "short_data": short_data,
        "timestamp": datetime.utcnow().isoformat(),
    }
    _cache[cache_key] = result
    _cache_ts[cache_key] = datetime.utcnow()
    return result


@router.get("/quote")
async def get_quote():
    """Live UPST price quote with key metrics."""
    return _yf.get_live_quote()


@router.get("/returns")
async def get_returns():
    """Multi-timeframe returns for UPST."""
    return _yf.get_returns()


@router.get("/ohlcv")
async def get_ohlcv(
    period: str = Query("1y", description="yfinance period: 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y"),
    interval: str = Query("1d", description="yfinance interval: 1m, 5m, 15m, 1h, 1d, 1wk, 1mo"),
    with_indicators: bool = Query(True, description="Include technical indicators"),
):
    """OHLCV data with optional technical indicators for charting."""
    df = _yf.get_historical(period, interval)
    if df.empty:
        return {"error": "No data available", "period": period, "interval": interval}
    return {
        "data": _tech.get_ohlcv_for_chart(df, with_indicators),
        "period": period,
        "interval": interval,
        "count": len(df),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/technical")
async def get_technical(
    timeframe: str = Query("1d", description="Timeframe: 1d, 1w, 1mo"),
):
    """Full technical analysis snapshot."""
    period_map = {"1d": "1y", "1w": "2y", "1mo": "5y"}
    interval_map = {"1d": "1d", "1w": "1wk", "1mo": "1mo"}

    period = period_map.get(timeframe, "1y")
    interval = interval_map.get(timeframe, "1d")

    df = _yf.get_historical(period, interval)
    if df.empty:
        return {"error": "No data", "timeframe": timeframe}

    snapshot = _tech.compute_full_snapshot(df, timeframe)
    return snapshot


@router.get("/multi-timeframe")
async def get_multi_timeframe():
    """Technical snapshots across all timeframes."""
    results = {}
    configs = [("1d", "1y", "1d"), ("1w", "2y", "1wk"), ("1mo", "5y", "1mo")]

    for tf, period, interval in configs:
        df = _yf.get_historical(period, interval)
        if not df.empty:
            results[tf] = _tech.compute_full_snapshot(df, tf)

    return {"timeframes": results, "timestamp": datetime.utcnow().isoformat()}


@router.get("/intraday")
async def get_intraday(
    interval: str = Query("5m", description="Intraday interval: 1m, 5m, 15m, 30m, 1h"),
):
    """Intraday OHLCV data."""
    df = _yf.get_historical("5d", interval)
    if df.empty:
        return {"error": "No intraday data", "interval": interval}
    return {
        "data": _tech.get_ohlcv_for_chart(df, True),
        "interval": interval,
        "count": len(df),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/peers")
async def get_peers():
    """Peer comparison data."""
    cache_key = "peers"
    if _is_fresh(cache_key, 300):  # 5 min cache
        return _cache[cache_key]

    peers = settings.peer_tickers + [settings.PRIMARY_BENCHMARK]
    peer_data = _yf.get_peer_data(peers)

    # Add UPST for comparison
    upst_quote = _yf.get_live_quote()
    upst_returns = _yf.get_returns()

    result = {
        "UPST": {
            "price": upst_quote.get("price"),
            "day_change_pct": upst_quote.get("day_change_pct"),
            "market_cap": upst_quote.get("market_cap"),
            "returns": upst_returns,
        },
        **peer_data,
        "timestamp": datetime.utcnow().isoformat(),
    }
    _cache[cache_key] = result
    _cache_ts[cache_key] = datetime.utcnow()
    return result


@router.get("/short-interest")
async def get_short_interest():
    """Short interest data."""
    return _yf.get_short_data()


@router.get("/all")
async def get_all_market_data():
    """Complete market data bundle."""
    return await _get_market_data()
