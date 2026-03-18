"""
UPST Intelligence Platform - FastAPI Application Entry Point
"""
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import asyncio

from app.core.config import settings
from app.models.database import init_db
from app.api.routes import market, options, fundamentals, funding, macro, scores, decisions, news, valuation

# Setup logging
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(settings.LOG_FILE, encoding="utf-8"),
    ]
)
logger = logging.getLogger(__name__)

# Global data cache for fast responses
_data_cache = {}
_last_update = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database and start background tasks."""
    logger.info("🚀 UPST Intelligence Platform starting up...")
    await init_db()
    logger.info("✅ Database initialized")

    # Start background refresh task
    task = asyncio.create_task(background_data_refresh())
    logger.info("✅ Background data refresh started")
    yield
    task.cancel()
    logger.info("👋 UPST Intelligence Platform shutting down")


app = FastAPI(
    title="UPST Intelligence Platform",
    description="Institutional-grade market intelligence for Upstart Holdings (UPST)",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS - allow frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routers
app.include_router(market.router, prefix="/api/market", tags=["Market Data"])
app.include_router(options.router, prefix="/api/options", tags=["Options"])
app.include_router(fundamentals.router, prefix="/api/fundamentals", tags=["Fundamentals"])
app.include_router(funding.router, prefix="/api/funding", tags=["Funding"])
app.include_router(macro.router, prefix="/api/macro", tags=["Macro"])
app.include_router(scores.router, prefix="/api/scores", tags=["Intelligence Scores"])
app.include_router(decisions.router, prefix="/api/decisions", tags=["Trade Decisions"])
app.include_router(news.router, prefix="/api/news", tags=["News & Sentiment"])
app.include_router(valuation.router, prefix="/api/valuation", tags=["Valuation"])


@app.get("/")
async def root():
    return {
        "platform": "UPST Intelligence Platform",
        "version": "1.0.0",
        "ticker": "UPST",
        "status": "operational",
        "timestamp": datetime.utcnow().isoformat(),
        "endpoints": {
            "market": "/api/market",
            "options": "/api/options",
            "fundamentals": "/api/fundamentals",
            "funding": "/api/funding",
            "macro": "/api/macro",
            "scores": "/api/scores",
            "decisions": "/api/decisions",
            "news": "/api/news",
            "valuation": "/api/valuation",
            "docs": "/docs",
        }
    }


@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "last_data_refresh": {k: v.isoformat() if v else None for k, v in _last_update.items()},
    }


@app.get("/api/dashboard")
async def get_executive_dashboard():
    """
    Executive Command Dashboard - aggregates all key metrics.
    This is the primary endpoint powering the main dashboard view.
    """
    from app.api.routes.market import _get_market_data
    from app.api.routes.scores import _compute_all_scores
    from app.api.routes.decisions import _get_decision

    try:
        market_data = await _get_market_data()
        all_scores = await _compute_all_scores()
        decision = await _get_decision()

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "ticker": "UPST",
            "market": {
                "price": market_data.get("quote", {}).get("price"),
                "day_change_pct": market_data.get("quote", {}).get("day_change_pct"),
                "volume": market_data.get("quote", {}).get("volume"),
                "relative_volume": market_data.get("quote", {}).get("relative_volume"),
                "market_cap": market_data.get("quote", {}).get("market_cap"),
                "week_52_high": market_data.get("quote", {}).get("week_52_high"),
                "week_52_low": market_data.get("quote", {}).get("week_52_low"),
                "returns": market_data.get("returns", {}),
            },
            "scores": all_scores.get("scores", {}),
            "composite": all_scores.get("composite", {}),
            "decision": {
                "action": decision.get("action"),
                "conviction": decision.get("conviction"),
                "summary": decision.get("recommendation_summary"),
                "price_levels": decision.get("price_levels", {}),
                "special_conditions": decision.get("special_conditions", []),
            },
            "technical": {
                "trend_regime": market_data.get("technical", {}).get("trend_regime"),
                "rsi": market_data.get("technical", {}).get("rsi_14"),
                "macd_bullish": market_data.get("technical", {}).get("macd_bullish"),
                "support_levels": market_data.get("technical", {}).get("support_levels", []),
                "resistance_levels": market_data.get("technical", {}).get("resistance_levels", []),
            },
        }
    except Exception as e:
        logger.error(f"Dashboard error: {e}")
        return JSONResponse(status_code=500, content={"error": str(e)})


async def background_data_refresh():
    """Background task that periodically refreshes data caches."""
    while True:
        try:
            logger.debug("Running background data refresh...")
            _last_update["background"] = datetime.utcnow()
        except Exception as e:
            logger.error(f"Background refresh error: {e}")
        await asyncio.sleep(settings.PRICE_UPDATE_INTERVAL)
