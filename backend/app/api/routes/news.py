"""UPST Intelligence Platform - News & Sentiment Routes"""
from fastapi import APIRouter
from datetime import datetime
import logging
from app.adapters.news_adapter import NewsAdapter

router = APIRouter()
logger = logging.getLogger(__name__)
_news = NewsAdapter()


@router.get("/feed")
async def get_news_feed():
    """Latest classified news articles."""
    articles = _news.get_all_news(limit_per_source=5)
    if not articles:
        articles = _news.get_placeholder_news()
    return {"articles": articles[:30], "count": len(articles), "timestamp": datetime.utcnow().isoformat()}


@router.get("/sentiment")
async def get_sentiment_summary():
    """Aggregated news sentiment."""
    return _news.get_sentiment_summary()


@router.get("/alerts")
async def get_news_alerts():
    """High-priority news alerts (funding, earnings, ratings changes)."""
    articles = _news.get_all_news()
    alerts = [a for a in articles if a.get("relevance_score", 0) >= 0.6
              and abs(a.get("sentiment_score", 0)) >= 0.3]
    return {
        "alerts": alerts[:10],
        "count": len(alerts),
        "timestamp": datetime.utcnow().isoformat(),
    }
