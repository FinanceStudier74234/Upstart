"""
UPST Intelligence Platform - FRED (Federal Reserve Economic Data) Adapter
Handles all macroeconomic data series
"""
import requests
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)


# Key FRED series relevant to UPST / marketplace lending
FRED_SERIES = {
    # Interest Rates
    "FEDFUNDS": "Federal Funds Rate",
    "DGS2": "2-Year Treasury Yield",
    "DGS10": "10-Year Treasury Yield",
    "DGS30": "30-Year Treasury Yield",
    "T10Y2Y": "10Y-2Y Treasury Spread (Yield Curve)",
    "SOFR": "Secured Overnight Financing Rate",
    "PRIME": "Prime Rate",

    # Inflation
    "CPIAUCSL": "Consumer Price Index (CPI YoY)",
    "CPILFESL": "Core CPI (ex Food & Energy)",
    "PCEPI": "PCE Price Index",

    # Employment
    "UNRATE": "Unemployment Rate",
    "ICSA": "Initial Jobless Claims",
    "PAYEMS": "Nonfarm Payrolls",

    # Consumer Credit
    "TOTALSL": "Total Consumer Credit Outstanding",
    "REVOLSL": "Revolving Credit (Credit Cards)",
    "NONREVSL": "Non-Revolving Credit (Personal Loans)",
    "DPSACBW027SBOG": "Delinquency Rate - Consumer Loans",
    "DPCREDIT": "Delinquency Rate - Credit Cards",

    # Credit/Spread Conditions
    "BAMLH0A0HYM2": "High Yield Spread (ICE BofA)",
    "BAMLC0A0CM": "Investment Grade Spread",
    "STLFSI4": "St. Louis Fed Financial Stress Index",

    # Consumer Confidence / Sentiment
    "UMCSENT": "University of Michigan Consumer Sentiment",
    "CSCICP03USM665S": "OECD Consumer Confidence Index",

    # Economic Activity
    "GDP": "Real GDP",
    "INDPRO": "Industrial Production Index",
    "RSAFS": "Retail Sales",
    "RECDP": "Recession Probability",
}

# Simplified series for quick loading (most relevant to UPST)
CORE_SERIES = [
    "FEDFUNDS", "DGS2", "DGS10", "T10Y2Y",
    "UNRATE", "CPIAUCSL", "BAMLH0A0HYM2",
    "DPSACBW027SBOG", "UMCSENT", "STLFSI4",
]


class FREDAdapter:
    """FRED API adapter for macroeconomic data."""

    BASE_URL = "https://api.stlouisfed.org/fred"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.FRED_API_KEY
        self._cache: Dict[str, Any] = {}
        self._cache_ts: Dict[str, datetime] = {}

    def _is_cached(self, key: str, ttl_hours: int = 1) -> bool:
        if key in self._cache_ts:
            return (datetime.utcnow() - self._cache_ts[key]).seconds < ttl_hours * 3600
        return False

    def _get(self, endpoint: str, params: Dict) -> Optional[Dict]:
        """Make FRED API request."""
        if not self.api_key:
            logger.warning("FRED API key not configured - using fallback data")
            return None
        params["api_key"] = self.api_key
        params["file_type"] = "json"
        try:
            resp = requests.get(f"{self.BASE_URL}/{endpoint}", params=params, timeout=10)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.error(f"FRED API error for {endpoint}: {e}")
            return None

    def get_series_latest(self, series_id: str) -> Optional[float]:
        """Get the latest value for a FRED series."""
        cache_key = f"latest_{series_id}"
        if self._is_cached(cache_key):
            return self._cache[cache_key]

        data = self._get("series/observations", {
            "series_id": series_id,
            "limit": 5,
            "sort_order": "desc",
            "observation_start": (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d"),
        })

        if data and "observations" in data:
            for obs in data["observations"]:
                try:
                    val = float(obs["value"])
                    self._cache[cache_key] = val
                    self._cache_ts[cache_key] = datetime.utcnow()
                    return val
                except (ValueError, KeyError):
                    continue
        return None

    def get_series_history(self, series_id: str, years: int = 3) -> pd.DataFrame:
        """Get historical series data."""
        start = (datetime.now() - timedelta(days=years * 365)).strftime("%Y-%m-%d")
        data = self._get("series/observations", {
            "series_id": series_id,
            "observation_start": start,
            "sort_order": "asc",
        })
        if not data or "observations" in data is False:
            return pd.DataFrame()
        try:
            rows = []
            for obs in data.get("observations", []):
                try:
                    rows.append({"date": obs["date"], "value": float(obs["value"])})
                except (ValueError, KeyError):
                    continue
            df = pd.DataFrame(rows)
            if not df.empty:
                df["date"] = pd.to_datetime(df["date"])
                df = df.set_index("date").sort_index()
            return df
        except Exception as e:
            logger.error(f"Error parsing FRED series {series_id}: {e}")
            return pd.DataFrame()

    def get_macro_snapshot(self) -> Dict[str, Any]:
        """Get current snapshot of all key macro indicators."""
        cache_key = "macro_snapshot"
        if self._is_cached(cache_key, ttl_hours=1):
            return self._cache[cache_key]

        snapshot = {
            "timestamp": datetime.utcnow().isoformat(),
            "source": "FRED",
            "indicators": {},
        }

        for series_id in CORE_SERIES:
            val = self.get_series_latest(series_id)
            snapshot["indicators"][series_id] = {
                "value": val,
                "name": FRED_SERIES.get(series_id, series_id),
                "available": val is not None,
            }

        # Compute derived metrics
        fed_funds = snapshot["indicators"].get("FEDFUNDS", {}).get("value")
        dgs2 = snapshot["indicators"].get("DGS2", {}).get("value")
        dgs10 = snapshot["indicators"].get("DGS10", {}).get("value")
        unrate = snapshot["indicators"].get("UNRATE", {}).get("value")
        cpi = snapshot["indicators"].get("CPIAUCSL", {}).get("value")
        hy_spread = snapshot["indicators"].get("BAMLH0A0HYM2", {}).get("value")
        delinquency = snapshot["indicators"].get("DPSACBW027SBOG", {}).get("value")
        fsi = snapshot["indicators"].get("STLFSI4", {}).get("value")

        snapshot["derived"] = {
            "real_rate": (fed_funds - cpi) if (fed_funds and cpi) else None,
            "yield_curve_slope": (dgs10 - dgs2) if (dgs10 and dgs2) else None,
            "rate_environment": self._classify_rate_env(fed_funds, dgs10),
            "credit_stress_level": self._classify_credit_stress(hy_spread, delinquency, fsi),
            "consumer_health": self._classify_consumer_health(unrate, cpi),
        }

        self._cache[cache_key] = snapshot
        self._cache_ts[cache_key] = datetime.utcnow()
        return snapshot

    def _classify_rate_env(self, fed_funds: Optional[float], dgs10: Optional[float]) -> str:
        """Classify current rate environment for UPST impact."""
        if fed_funds is None:
            return "unknown"
        if fed_funds >= 5.0:
            return "very_high_rates"  # Worst for UPST
        elif fed_funds >= 3.5:
            return "elevated_rates"  # Bad for UPST
        elif fed_funds >= 2.0:
            return "moderate_rates"  # Neutral
        else:
            return "low_rates"  # Best for UPST

    def _classify_credit_stress(self, hy_spread: Optional[float],
                                  delinquency: Optional[float],
                                  fsi: Optional[float]) -> str:
        """Classify overall credit stress level."""
        stress_score = 0
        count = 0

        if hy_spread is not None:
            count += 1
            if hy_spread > 600: stress_score += 3
            elif hy_spread > 400: stress_score += 2
            elif hy_spread > 300: stress_score += 1

        if delinquency is not None:
            count += 1
            if delinquency > 4: stress_score += 3
            elif delinquency > 2.5: stress_score += 2
            elif delinquency > 2: stress_score += 1

        if fsi is not None:
            count += 1
            if fsi > 1: stress_score += 3
            elif fsi > 0: stress_score += 1

        if count == 0:
            return "unknown"

        avg = stress_score / count
        if avg >= 2.5: return "severe"
        elif avg >= 1.5: return "elevated"
        elif avg >= 0.5: return "moderate"
        else: return "low"

    def _classify_consumer_health(self, unrate: Optional[float], cpi: Optional[float]) -> str:
        """Classify consumer health for lending demand."""
        if unrate is None:
            return "unknown"
        if unrate <= 4.0 and (cpi is None or cpi <= 3.0):
            return "strong"
        elif unrate <= 5.0:
            return "moderate"
        elif unrate <= 6.5:
            return "weakening"
        else:
            return "weak"

    def get_fallback_macro(self) -> Dict[str, Any]:
        """Return placeholder macro data when FRED API is unavailable."""
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "source": "fallback_estimate",
            "warning": "FRED API not configured - using placeholder values",
            "indicators": {
                "FEDFUNDS": {"value": 4.33, "name": "Federal Funds Rate", "available": False},
                "DGS2": {"value": 4.10, "name": "2-Year Treasury Yield", "available": False},
                "DGS10": {"value": 4.30, "name": "10-Year Treasury Yield", "available": False},
                "T10Y2Y": {"value": 0.20, "name": "10Y-2Y Spread", "available": False},
                "UNRATE": {"value": 4.1, "name": "Unemployment Rate", "available": False},
                "CPIAUCSL": {"value": 3.0, "name": "CPI YoY", "available": False},
                "BAMLH0A0HYM2": {"value": 330, "name": "HY Spread", "available": False},
                "DPSACBW027SBOG": {"value": 2.8, "name": "Consumer Loan Delinquency", "available": False},
                "UMCSENT": {"value": 67, "name": "Consumer Sentiment", "available": False},
                "STLFSI4": {"value": 0.1, "name": "Financial Stress Index", "available": False},
            },
            "derived": {
                "real_rate": 1.33,
                "yield_curve_slope": 0.20,
                "rate_environment": "elevated_rates",
                "credit_stress_level": "moderate",
                "consumer_health": "moderate",
            }
        }

    def get_macro_data(self) -> Dict[str, Any]:
        """Get macro data - live if API key available, fallback otherwise."""
        if self.api_key:
            data = self.get_macro_snapshot()
            # Fill any missing with fallback
            fallback = self.get_fallback_macro()
            for k, v in fallback["indicators"].items():
                if k not in data["indicators"] or not data["indicators"][k].get("available"):
                    data["indicators"][k] = v
            return data
        else:
            return self.get_fallback_macro()
