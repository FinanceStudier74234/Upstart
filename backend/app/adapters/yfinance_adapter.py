"""
UPST Intelligence Platform - yFinance Market Data Adapter
Handles all equity market data: price, volume, options chain, fundamentals
"""
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
import logging
import asyncio
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)
executor = ThreadPoolExecutor(max_workers=4)

# Try to import fallback data
try:
    from app.adapters.fallback_data import (
        get_fallback_quote, get_fallback_returns, get_fallback_ohlcv,
        get_fallback_fundamentals, get_fallback_options_chain
    )
    _HAS_FALLBACK = True
except ImportError:
    _HAS_FALLBACK = False


class YFinanceAdapter:
    """Primary market data adapter using yfinance (free, no API key required)."""

    def __init__(self, ticker: str = "UPST"):
        self.ticker = ticker
        self._ticker_obj = None
        self._cache: Dict[str, Any] = {}
        self._cache_ts: Dict[str, datetime] = {}
        self.cache_ttl = 30  # seconds

    def _get_ticker(self) -> yf.Ticker:
        if self._ticker_obj is None:
            self._ticker_obj = yf.Ticker(self.ticker)
        return self._ticker_obj

    def _is_cached(self, key: str, ttl: int = None) -> bool:
        ttl = ttl or self.cache_ttl
        if key in self._cache_ts:
            return (datetime.utcnow() - self._cache_ts[key]).seconds < ttl
        return False

    def _set_cache(self, key: str, value: Any) -> None:
        self._cache[key] = value
        self._cache_ts[key] = datetime.utcnow()

    # ─── Live Quote ──────────────────────────────────────────────────────────

    def get_live_quote(self) -> Dict[str, Any]:
        """Get real-time quote data."""
        cache_key = f"quote_{self.ticker}"
        if self._is_cached(cache_key, 15):
            return self._cache[cache_key]
        try:
            # Quick connectivity check
            import socket
            try:
                socket.setdefaulttimeout(3)
                socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(("8.8.8.8", 53))
            except:
                logger.warning("No network connectivity - using fallback data")
                if _HAS_FALLBACK:
                    result = get_fallback_quote(self.ticker)
                    self._set_cache(cache_key, result)
                    return result
            t = self._get_ticker()
            info = t.fast_info
            hist = t.history(period="2d", interval="1m")

            # Get today's bars
            today = datetime.now().date()
            today_bars = hist[hist.index.date == today] if not hist.empty else pd.DataFrame()

            current_price = float(info.last_price) if hasattr(info, 'last_price') and info.last_price else 0.0
            prev_close = float(info.previous_close) if hasattr(info, 'previous_close') and info.previous_close else current_price
            day_change = current_price - prev_close
            day_change_pct = (day_change / prev_close * 100) if prev_close else 0

            result = {
                "ticker": self.ticker,
                "price": current_price,
                "prev_close": prev_close,
                "day_change": day_change,
                "day_change_pct": day_change_pct,
                "day_open": float(info.open) if hasattr(info, 'open') and info.open else current_price,
                "day_high": float(today_bars["High"].max()) if not today_bars.empty else current_price,
                "day_low": float(today_bars["Low"].min()) if not today_bars.empty else current_price,
                "volume": int(today_bars["Volume"].sum()) if not today_bars.empty else 0,
                "avg_volume_3m": int(info.three_month_average_volume) if hasattr(info, 'three_month_average_volume') and info.three_month_average_volume else 0,
                "market_cap": float(info.market_cap) if hasattr(info, 'market_cap') and info.market_cap else 0,
                "week_52_high": float(info.year_high) if hasattr(info, 'year_high') and info.year_high else 0,
                "week_52_low": float(info.year_low) if hasattr(info, 'year_low') and info.year_low else 0,
                "timestamp": datetime.utcnow().isoformat(),
                "source": "yfinance",
            }

            # Relative volume
            if result["avg_volume_3m"] > 0 and result["volume"] > 0:
                result["relative_volume"] = result["volume"] / result["avg_volume_3m"]
            else:
                result["relative_volume"] = 1.0

            self._set_cache(cache_key, result)
            return result
        except Exception as e:
            logger.error(f"Error fetching live quote for {self.ticker}: {e}")
            if _HAS_FALLBACK:
                return get_fallback_quote(self.ticker)
            return {"ticker": self.ticker, "price": 0.0, "error": str(e)}

    # ─── Historical OHLCV ─────────────────────────────────────────────────────

    def get_historical(self, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
        """Get OHLCV historical data."""
        cache_key = f"hist_{self.ticker}_{period}_{interval}"
        ttl = 60 if interval in ["1m", "5m", "15m"] else 3600
        if self._is_cached(cache_key, ttl):
            return self._cache[cache_key]
        try:
            t = self._get_ticker()
            df = t.history(period=period, interval=interval)
            df.index = pd.to_datetime(df.index)
            if not df.empty:
                self._set_cache(cache_key, df)
            return df
        except Exception as e:
            logger.error(f"Error fetching history {period}/{interval}: {e}")
            # Return fallback synthetic OHLCV as DataFrame
            if _HAS_FALLBACK:
                bars = get_fallback_ohlcv(252)
                df = pd.DataFrame(bars)
                df["Date"] = pd.to_datetime(df["date"])
                df = df.set_index("Date").drop(columns=["date"])
                df.columns = ["Open", "High", "Low", "Close", "Volume"]
                return df
            return pd.DataFrame()

    def get_multi_timeframe(self) -> Dict[str, pd.DataFrame]:
        """Fetch multiple timeframes for comprehensive analysis."""
        configs = [
            ("5d", "5m", "intraday_5m"),
            ("1mo", "1h", "intraday_1h"),
            ("6mo", "1d", "daily"),
            ("2y", "1wk", "weekly"),
            ("5y", "1mo", "monthly"),
        ]
        result = {}
        for period, interval, name in configs:
            df = self.get_historical(period, interval)
            if not df.empty:
                result[name] = df
        return result

    # ─── Company Info / Fundamentals ─────────────────────────────────────────

    def get_info(self) -> Dict[str, Any]:
        """Get company fundamentals from yfinance."""
        cache_key = f"info_{self.ticker}"
        if self._is_cached(cache_key, 3600):
            return self._cache[cache_key]
        try:
            t = self._get_ticker()
            info = t.info
            self._set_cache(cache_key, info)
            return info
        except Exception as e:
            logger.error(f"Error fetching info: {e}")
            if _HAS_FALLBACK:
                return get_fallback_fundamentals()
            return {}

    def get_fundamentals_summary(self) -> Dict[str, Any]:
        """Parse key fundamentals from yfinance info."""
        info = self.get_info()
        if not info or info.get("source") == "fallback_sample_data":
            if _HAS_FALLBACK:
                return get_fallback_fundamentals()
        quote = self.get_live_quote()

        price = quote.get("price", 0)
        market_cap = quote.get("market_cap", 0)

        revenue_ttm = info.get("totalRevenue", 0) or 0
        enterprise_value = info.get("enterpriseValue", 0) or 0
        shares_outstanding = info.get("sharesOutstanding", 0) or 0
        cash = info.get("totalCash", 0) or 0
        total_debt = info.get("totalDebt", 0) or 0
        gross_profit = info.get("grossProfits", 0) or 0
        ebitda = info.get("ebitda", 0) or 0
        eps_ttm = info.get("trailingEps", 0) or 0
        pe_ratio = info.get("trailingPE", 0) or 0
        ps_ratio = info.get("priceToSalesTrailing12Months", 0) or 0
        book_value = info.get("bookValue", 0) or 0
        pb_ratio = info.get("priceToBook", 0) or 0
        short_float = info.get("shortPercentOfFloat", 0) or 0
        short_ratio = info.get("shortRatio", 0) or 0
        float_shares = info.get("floatShares", 0) or 0
        gross_margin = info.get("grossMargins", 0) or 0
        ebitda_margin = (ebitda / revenue_ttm) if revenue_ttm else 0

        ev_revenue = (enterprise_value / revenue_ttm) if revenue_ttm else 0
        net_debt = total_debt - cash

        return {
            "ticker": self.ticker,
            "price": price,
            "market_cap": market_cap,
            "market_cap_m": market_cap / 1e6,
            "enterprise_value": enterprise_value,
            "enterprise_value_m": enterprise_value / 1e6,
            "revenue_ttm": revenue_ttm,
            "revenue_ttm_m": revenue_ttm / 1e6,
            "gross_profit": gross_profit,
            "ebitda": ebitda,
            "eps_ttm": eps_ttm,
            "pe_ratio": pe_ratio,
            "ps_ratio": ps_ratio,
            "pb_ratio": pb_ratio,
            "ev_revenue": ev_revenue,
            "gross_margin": gross_margin,
            "ebitda_margin": ebitda_margin,
            "cash": cash,
            "cash_m": cash / 1e6,
            "total_debt": total_debt,
            "total_debt_m": total_debt / 1e6,
            "net_debt": net_debt,
            "net_debt_m": net_debt / 1e6,
            "shares_outstanding": shares_outstanding,
            "float_shares": float_shares,
            "short_float": short_float,
            "short_ratio": short_ratio,
            "book_value": book_value,
            "revenue_growth": info.get("revenueGrowth", 0) or 0,
            "earnings_growth": info.get("earningsGrowth", 0) or 0,
            "analyst_target": info.get("targetMeanPrice", 0) or 0,
            "analyst_low": info.get("targetLowPrice", 0) or 0,
            "analyst_high": info.get("targetHighPrice", 0) or 0,
            "analyst_rating": info.get("recommendationMean", 0) or 0,
            "beta": info.get("beta", 1.0) or 1.0,
            "sector": info.get("sector", "Technology"),
            "industry": info.get("industry", "Financial Technology"),
            "employees": info.get("fullTimeEmployees", 0) or 0,
            "timestamp": datetime.utcnow().isoformat(),
        }

    # ─── Returns Calculation ─────────────────────────────────────────────────

    def get_returns(self) -> Dict[str, float]:
        """Calculate returns across multiple timeframes."""
        try:
            df = self.get_historical("2y", "1d")
            if df.empty:
                return {}

            price = df["Close"].iloc[-1]
            closes = df["Close"]

            def ret(days):
                if len(closes) > days:
                    past = closes.iloc[-(days + 1)]
                    return (price - past) / past * 100
                return None

            # Business days approximations
            return {
                "1d": ret(1),
                "5d": ret(5),
                "1m": ret(21),
                "3m": ret(63),
                "6m": ret(126),
                "ytd": self._ytd_return(closes),
                "1y": ret(252),
                "2y": ret(504),
                "timestamp": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.error(f"Error calculating returns: {e}")
            if _HAS_FALLBACK:
                return get_fallback_returns()
            return {}

    def _ytd_return(self, closes: pd.Series) -> Optional[float]:
        try:
            year_start = closes[closes.index.year == datetime.now().year]
            if not year_start.empty:
                first_price = year_start.iloc[0]
                last_price = closes.iloc[-1]
                return (last_price - first_price) / first_price * 100
        except:
            pass
        return None

    # ─── Options Chain ────────────────────────────────────────────────────────

    def get_options_chain(self, expiration: Optional[str] = None) -> Dict[str, Any]:
        """Get complete options chain data."""
        cache_key = f"options_{self.ticker}_{expiration or 'all'}"
        if self._is_cached(cache_key, 60):
            return self._cache[cache_key]
        try:
            t = self._get_ticker()
            expirations = list(t.options)

            if not expirations:
                return {"error": "No options data available", "expirations": []}

            all_calls = []
            all_puts = []

            # Fetch all expirations or specific one
            target_exps = [expiration] if expiration else expirations[:8]  # limit to 8 nearest

            for exp in target_exps:
                try:
                    chain = t.option_chain(exp)
                    calls_df = chain.calls.copy()
                    puts_df = chain.puts.copy()

                    calls_df["expiration"] = exp
                    calls_df["type"] = "call"
                    puts_df["expiration"] = exp
                    puts_df["type"] = "put"

                    all_calls.append(calls_df)
                    all_puts.append(puts_df)
                except Exception as e:
                    logger.warning(f"Error fetching options for {exp}: {e}")

            calls = pd.concat(all_calls, ignore_index=True) if all_calls else pd.DataFrame()
            puts = pd.concat(all_puts, ignore_index=True) if all_puts else pd.DataFrame()

            result = {
                "ticker": self.ticker,
                "expirations": expirations,
                "calls": self._options_df_to_list(calls),
                "puts": self._options_df_to_list(puts),
                "timestamp": datetime.utcnow().isoformat(),
                "source": "yfinance",
            }

            self._set_cache(cache_key, result)
            return result
        except Exception as e:
            logger.error(f"Error fetching options chain: {e}")
            if _HAS_FALLBACK:
                return get_fallback_options_chain()
            return {"error": str(e), "expirations": [], "calls": [], "puts": []}

    def _options_df_to_list(self, df: pd.DataFrame) -> List[Dict]:
        if df.empty:
            return []
        cols = ["strike", "bid", "ask", "lastPrice", "volume", "openInterest",
                "impliedVolatility", "inTheMoney", "expiration", "type", "contractSymbol"]
        cols = [c for c in cols if c in df.columns]
        df = df[cols].copy()
        df = df.fillna(0)
        return df.to_dict("records")

    # ─── Peer Comparison ─────────────────────────────────────────────────────

    def get_peer_data(self, peers: List[str]) -> Dict[str, Dict]:
        """Get basic data for peer comparison."""
        result = {}
        for peer in peers:
            try:
                adapter = YFinanceAdapter(peer)
                quote = adapter.get_live_quote()
                returns = adapter.get_returns()
                result[peer] = {
                    "price": quote.get("price", 0),
                    "day_change_pct": quote.get("day_change_pct", 0),
                    "market_cap": quote.get("market_cap", 0),
                    "returns": returns,
                }
            except Exception as e:
                logger.warning(f"Error fetching peer {peer}: {e}")
        return result

    # ─── Earnings / Financial Statements ─────────────────────────────────────

    def get_earnings(self) -> Dict[str, Any]:
        """Get quarterly earnings history."""
        try:
            t = self._get_ticker()
            earnings = t.quarterly_earnings
            financials = t.quarterly_financials
            balance = t.quarterly_balance_sheet

            result = {
                "quarterly_earnings": earnings.to_dict() if earnings is not None and not earnings.empty else {},
                "quarterly_financials": financials.to_dict() if financials is not None and not financials.empty else {},
                "balance_sheet": balance.to_dict() if balance is not None and not balance.empty else {},
                "calendar": {},
            }

            # Try to get earnings calendar
            try:
                cal = t.calendar
                if cal is not None:
                    result["calendar"] = cal.to_dict() if hasattr(cal, 'to_dict') else {}
            except:
                pass

            return result
        except Exception as e:
            logger.error(f"Error fetching earnings: {e}")
            return {}

    # ─── Short Interest ───────────────────────────────────────────────────────

    def get_short_data(self) -> Dict[str, Any]:
        """Get short interest data."""
        info = self.get_info()
        return {
            "short_interest": info.get("sharesShort", 0) or 0,
            "short_float_pct": (info.get("shortPercentOfFloat", 0) or 0) * 100,
            "short_ratio_days": info.get("shortRatio", 0) or 0,
            "shares_outstanding": info.get("sharesOutstanding", 0) or 0,
            "float_shares": info.get("floatShares", 0) or 0,
            "timestamp": datetime.utcnow().isoformat(),
        }

    async def get_live_quote_async(self) -> Dict[str, Any]:
        """Async wrapper for live quote."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(executor, self.get_live_quote)

    async def get_historical_async(self, period: str, interval: str) -> pd.DataFrame:
        """Async wrapper for historical data."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(executor, self.get_historical, period, interval)

    async def get_options_chain_async(self, expiration: Optional[str] = None) -> Dict:
        """Async wrapper for options chain."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(executor, self.get_options_chain, expiration)
