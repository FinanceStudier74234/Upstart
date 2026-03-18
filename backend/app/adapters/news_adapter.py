"""
UPST Intelligence Platform - News & Sentiment Adapter
Fetches news from multiple sources and classifies sentiment
"""
try:
    import feedparser
    _HAS_FEEDPARSER = True
except ImportError:
    _HAS_FEEDPARSER = False
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import logging
import re
from app.core.config import settings

logger = logging.getLogger(__name__)

# RSS feeds relevant to UPST
RSS_FEEDS = {
    "upstart_ir": "https://ir.upstart.com/news-releases/rss",
    "seekingalpha_upst": "https://seekingalpha.com/symbol/UPST/news.xml",
    "yahoo_finance_upst": "https://feeds.finance.yahoo.com/rss/2.0/headline?s=UPST&region=US&lang=en-US",
    "fintech_news": "https://www.fintechnews.org/feed/",
    "creditunions_news": "https://newsroom.cuna.org/feed/",
}

# Sentiment classification keywords
SENTIMENT_RULES = {
    "bullish_funding": [
        "new funding", "forward flow", "warehouse facility", "committed capital",
        "funding agreement", "institutional investor", "billion commitment",
        "million commitment", "funding partner", "expanded facility",
        "credit facility increased", "new capital", "funding secured",
    ],
    "bearish_funding": [
        "funding withdrawn", "facility expired", "funding cut", "funding reduced",
        "covenant breach", "waiver requested", "funding shortfall",
        "funding concerns", "capital withdrawn", "lender withdrawal",
        "maturity extended", "funding dried", "liquidity concern",
    ],
    "bullish_origination": [
        "origination growth", "record originations", "volume increased",
        "origination up", "loan growth", "increased conversions",
        "strong demand", "origination beat", "volume beat",
        "new product launch", "expanding market",
    ],
    "bearish_origination": [
        "origination decline", "volume down", "origination fell",
        "reduced originations", "lower volume", "origination miss",
        "slowing growth", "demand weakness", "origination shortfall",
    ],
    "bullish_valuation": [
        "upgrade", "price target raised", "outperform", "buy rating",
        "strong buy", "analyst upgrade", "price target increase",
        "bullish", "overweight", "positive outlook",
    ],
    "bearish_valuation": [
        "downgrade", "price target cut", "underperform", "sell rating",
        "negative outlook", "analyst downgrade", "below expectations",
        "guidance cut", "miss expectations",
    ],
    "bullish_options_flow": [
        "call buying", "bullish options", "call sweep", "unusual call activity",
        "options bullish", "large call", "bullish flow",
    ],
    "bearish_options_flow": [
        "put buying", "bearish options", "put sweep", "unusual put activity",
        "options bearish", "large put", "bearish flow", "protective puts",
    ],
    "macro_positive": [
        "rate cut", "fed pivot", "lower rates", "inflation declining",
        "economic resilience", "strong employment", "consumer strength",
        "credit improving", "spreads tightening",
    ],
    "macro_negative": [
        "rate hike", "higher for longer", "inflation rising", "recession risk",
        "credit stress", "spreads widening", "unemployment rising",
        "consumer weakness", "financial stress", "delinquency rising",
    ],
}


class NewsAdapter:
    """Multi-source news adapter with sentiment classification."""

    def __init__(self):
        self.news_api_key = settings.NEWS_API_KEY
        self._cache: Dict[str, Any] = {}
        self._cache_ts: Dict[str, datetime] = {}

    def _is_cached(self, key: str, minutes: int = 15) -> bool:
        if key in self._cache_ts:
            return (datetime.utcnow() - self._cache_ts[key]).seconds < minutes * 60
        return False

    def fetch_rss(self, feed_name: str, url: str, limit: int = 10) -> List[Dict]:
        """Fetch and parse RSS feed."""
        if not _HAS_FEEDPARSER:
            return []
        try:
            feed = feedparser.parse(url)
            articles = []
            for entry in feed.entries[:limit]:
                published = None
                if hasattr(entry, 'published_parsed') and entry.published_parsed:
                    published = datetime(*entry.published_parsed[:6])

                articles.append({
                    "title": getattr(entry, 'title', ''),
                    "content": getattr(entry, 'summary', '') or getattr(entry, 'description', ''),
                    "url": getattr(entry, 'link', ''),
                    "published_at": published.isoformat() if published else None,
                    "source": feed_name,
                })
            return articles
        except Exception as e:
            logger.warning(f"RSS fetch failed for {feed_name}: {e}")
            return []

    def fetch_newsapi(self, query: str = "Upstart Holdings UPST", limit: int = 20) -> List[Dict]:
        """Fetch from NewsAPI if key is available."""
        if not self.news_api_key:
            return []
        try:
            from_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
            resp = requests.get(
                "https://newsapi.org/v2/everything",
                params={
                    "q": query,
                    "from": from_date,
                    "sortBy": "relevancy",
                    "pageSize": limit,
                    "apiKey": self.news_api_key,
                    "language": "en",
                },
                timeout=10
            )
            data = resp.json()
            articles = []
            for item in data.get("articles", []):
                articles.append({
                    "title": item.get("title", ""),
                    "content": item.get("content") or item.get("description", ""),
                    "url": item.get("url", ""),
                    "published_at": item.get("publishedAt"),
                    "source": item.get("source", {}).get("name", "NewsAPI"),
                })
            return articles
        except Exception as e:
            logger.error(f"NewsAPI error: {e}")
            return []

    def classify_sentiment(self, text: str) -> Dict[str, Any]:
        """Classify news article into sentiment categories."""
        if not text:
            return {"class": "neutral", "score": 0.0}

        text_lower = text.lower()
        scores: Dict[str, float] = {}

        for sentiment_class, keywords in SENTIMENT_RULES.items():
            count = sum(1 for kw in keywords if kw.lower() in text_lower)
            if count > 0:
                scores[sentiment_class] = min(count * 0.2, 1.0)

        if not scores:
            return {"class": "neutral", "score": 0.0}

        # Find dominant sentiment
        top_class = max(scores, key=scores.get)
        top_score = scores[top_class]

        # Determine overall directional score (-1 to 1)
        bullish_total = sum(v for k, v in scores.items() if k.startswith("bullish") or k.startswith("macro_positive"))
        bearish_total = sum(v for k, v in scores.items() if k.startswith("bearish") or k.startswith("macro_negative"))
        overall_score = (bullish_total - bearish_total) / max(bullish_total + bearish_total, 0.01)

        return {
            "class": top_class,
            "score": overall_score,
            "breakdown": scores,
        }

    def get_all_news(self, limit_per_source: int = 5) -> List[Dict]:
        """Fetch and classify news from all sources."""
        cache_key = "all_news"
        if self._is_cached(cache_key, minutes=15):
            return self._cache[cache_key]

        all_articles = []

        # RSS feeds
        for feed_name, url in RSS_FEEDS.items():
            articles = self.fetch_rss(feed_name, url, limit_per_source)
            all_articles.extend(articles)

        # NewsAPI
        newsapi_articles = self.fetch_newsapi(limit=limit_per_source * 3)
        all_articles.extend(newsapi_articles)

        # Classify and score each article
        for article in all_articles:
            text = f"{article.get('title', '')} {article.get('content', '')}"
            sentiment = self.classify_sentiment(text)
            article["sentiment_class"] = sentiment["class"]
            article["sentiment_score"] = sentiment["score"]
            article["sentiment_breakdown"] = sentiment.get("breakdown", {})

            # Relevance score for UPST
            upst_mentions = sum(1 for kw in ["upstart", "upst", "marketplace lending", "ai lending"]
                               if kw in text.lower())
            article["relevance_score"] = min(upst_mentions * 0.3, 1.0)

        # Sort by relevance and recency
        all_articles.sort(key=lambda x: (x.get("relevance_score", 0), x.get("published_at", "")), reverse=True)

        self._cache[cache_key] = all_articles[:50]
        self._cache_ts[cache_key] = datetime.utcnow()
        return all_articles[:50]

    def get_sentiment_summary(self) -> Dict[str, Any]:
        """Aggregate sentiment across all recent news."""
        articles = self.get_all_news()

        if not articles:
            return {
                "overall_score": 0.0,
                "sentiment_class": "neutral",
                "article_count": 0,
                "breakdown": {},
            }

        # Weight recent articles more heavily
        total_score = 0
        total_weight = 0
        class_counts: Dict[str, int] = {}

        for i, article in enumerate(articles[:30]):
            weight = 1.0 / (1 + i * 0.1)  # Decay weight
            score = article.get("sentiment_score", 0) * article.get("relevance_score", 0.1)
            total_score += score * weight
            total_weight += weight

            cls = article.get("sentiment_class", "neutral")
            class_counts[cls] = class_counts.get(cls, 0) + 1

        avg_score = total_score / max(total_weight, 1)

        # Classify overall sentiment
        if avg_score > 0.3:
            overall = "bullish"
        elif avg_score > 0.1:
            overall = "mildly_bullish"
        elif avg_score < -0.3:
            overall = "bearish"
        elif avg_score < -0.1:
            overall = "mildly_bearish"
        else:
            overall = "neutral"

        return {
            "overall_score": avg_score,
            "sentiment_class": overall,
            "article_count": len(articles),
            "class_breakdown": class_counts,
            "top_articles": articles[:5],
            "timestamp": datetime.utcnow().isoformat(),
        }

    def get_placeholder_news(self) -> List[Dict]:
        """Return placeholder news items when feeds are unavailable."""
        return [
            {
                "title": "Upstart Holdings Reports Q4 2024 Financial Results",
                "content": "Upstart (NASDAQ: UPST) today announced financial results for Q4 2024, with transaction volume increasing and funding environment improving.",
                "source": "IR Press Release",
                "published_at": "2025-02-12",
                "sentiment_class": "bullish_origination",
                "sentiment_score": 0.7,
                "relevance_score": 1.0,
            },
            {
                "title": "Federal Reserve Holds Rates Steady",
                "content": "The Federal Reserve held interest rates steady at its latest meeting, signaling potential cuts later in the year.",
                "source": "Financial News",
                "published_at": "2025-01-29",
                "sentiment_class": "macro_positive",
                "sentiment_score": 0.4,
                "relevance_score": 0.6,
            },
        ]
