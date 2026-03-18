"""
UPST Intelligence Platform - Technical Analysis Engine
Computes all technical indicators, support/resistance, trend regimes, buy/sell zones
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class TechnicalEngine:
    """
    Full-featured technical analysis engine.
    Computes indicators, identifies regimes, generates trade levels.
    """

    def __init__(self):
        pass

    # ─── Moving Averages ─────────────────────────────────────────────────────

    def compute_sma(self, series: pd.Series, period: int) -> pd.Series:
        return series.rolling(window=period, min_periods=1).mean()

    def compute_ema(self, series: pd.Series, period: int) -> pd.Series:
        return series.ewm(span=period, adjust=False).mean()

    def compute_vwap(self, df: pd.DataFrame) -> pd.Series:
        """Compute VWAP (volume weighted average price)."""
        try:
            typical = (df["High"] + df["Low"] + df["Close"]) / 3
            return (typical * df["Volume"]).cumsum() / df["Volume"].cumsum()
        except Exception:
            return df["Close"]

    # ─── Oscillators ─────────────────────────────────────────────────────────

    def compute_rsi(self, series: pd.Series, period: int = 14) -> pd.Series:
        delta = series.diff()
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)
        avg_gain = gain.ewm(com=period - 1, min_periods=period).mean()
        avg_loss = loss.ewm(com=period - 1, min_periods=period).mean()
        rs = avg_gain / avg_loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))
        return rsi.fillna(50)

    def compute_macd(self, series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
        ema_fast = self.compute_ema(series, fast)
        ema_slow = self.compute_ema(series, slow)
        macd_line = ema_fast - ema_slow
        signal_line = self.compute_ema(macd_line, signal)
        histogram = macd_line - signal_line
        return {"macd": macd_line, "signal": signal_line, "hist": histogram}

    def compute_bollinger_bands(self, series: pd.Series, period: int = 20, std_dev: float = 2.0) -> Dict[str, pd.Series]:
        sma = self.compute_sma(series, period)
        std = series.rolling(window=period, min_periods=1).std()
        upper = sma + std_dev * std
        lower = sma - std_dev * std
        pct_b = (series - lower) / (upper - lower).replace(0, np.nan)
        return {"upper": upper, "middle": sma, "lower": lower, "pct_b": pct_b}

    def compute_atr(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        hl = df["High"] - df["Low"]
        hc = (df["High"] - df["Close"].shift(1)).abs()
        lc = (df["Low"] - df["Close"].shift(1)).abs()
        true_range = pd.concat([hl, hc, lc], axis=1).max(axis=1)
        return true_range.ewm(com=period - 1, min_periods=period).mean()

    def compute_stochastic(self, df: pd.DataFrame, k_period: int = 14, d_period: int = 3) -> Dict[str, pd.Series]:
        low_min = df["Low"].rolling(k_period).min()
        high_max = df["High"].rolling(k_period).max()
        k = 100 * (df["Close"] - low_min) / (high_max - low_min).replace(0, np.nan)
        d = k.rolling(d_period).mean()
        return {"k": k.fillna(50), "d": d.fillna(50)}

    # ─── Support / Resistance ─────────────────────────────────────────────────

    def find_support_resistance(self, df: pd.DataFrame, window: int = 10, min_touches: int = 2) -> Dict[str, List[float]]:
        """Find key support and resistance levels using price pivots."""
        if len(df) < window * 2:
            return {"support": [], "resistance": []}

        highs = df["High"].values
        lows = df["Low"].values
        closes = df["Close"].values

        pivot_highs = []
        pivot_lows = []

        for i in range(window, len(df) - window):
            if highs[i] == max(highs[i - window:i + window + 1]):
                pivot_highs.append(highs[i])
            if lows[i] == min(lows[i - window:i + window + 1]):
                pivot_lows.append(lows[i])

        current_price = closes[-1]

        # Cluster nearby levels
        resistance_levels = self._cluster_levels(
            [p for p in pivot_highs if p > current_price]
        )
        support_levels = self._cluster_levels(
            [p for p in pivot_lows if p < current_price]
        )

        # Add moving average levels as dynamic S/R
        if len(df) >= 200:
            sma_200 = self.compute_sma(df["Close"], 200).iloc[-1]
            if sma_200 < current_price:
                support_levels.append(round(sma_200, 2))
            else:
                resistance_levels.append(round(sma_200, 2))

        if len(df) >= 50:
            sma_50 = self.compute_sma(df["Close"], 50).iloc[-1]
            if sma_50 < current_price:
                support_levels.append(round(sma_50, 2))
            else:
                resistance_levels.append(round(sma_50, 2))

        support_levels = sorted(set([round(x, 2) for x in support_levels]), reverse=True)[:5]
        resistance_levels = sorted(set([round(x, 2) for x in resistance_levels]))[:5]

        return {"support": support_levels, "resistance": resistance_levels}

    def _cluster_levels(self, levels: List[float], tolerance: float = 0.02) -> List[float]:
        """Cluster nearby price levels."""
        if not levels:
            return []
        levels = sorted(levels)
        clusters = []
        current_cluster = [levels[0]]
        for level in levels[1:]:
            if (level - current_cluster[-1]) / max(current_cluster[-1], 0.01) < tolerance:
                current_cluster.append(level)
            else:
                clusters.append(np.mean(current_cluster))
                current_cluster = [level]
        clusters.append(np.mean(current_cluster))
        return clusters

    # ─── Regime Detection ─────────────────────────────────────────────────────

    def detect_trend_regime(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Detect current trend regime across multiple timeframes."""
        if len(df) < 20:
            return {"regime": "unknown", "strength": 0}

        closes = df["Close"]
        current = closes.iloc[-1]

        sma20 = self.compute_sma(closes, 20).iloc[-1] if len(closes) >= 20 else current
        sma50 = self.compute_sma(closes, 50).iloc[-1] if len(closes) >= 50 else current
        sma200 = self.compute_sma(closes, 200).iloc[-1] if len(closes) >= 200 else current
        ema9 = self.compute_ema(closes, 9).iloc[-1]
        rsi = self.compute_rsi(closes).iloc[-1]

        # MA alignment scoring
        ma_score = 0
        if current > sma20: ma_score += 1
        if current > sma50: ma_score += 1
        if current > sma200: ma_score += 1
        if sma20 > sma50: ma_score += 1
        if sma50 > sma200: ma_score += 1

        # MACD
        macd_data = self.compute_macd(closes)
        macd_bullish = macd_data["macd"].iloc[-1] > macd_data["signal"].iloc[-1]
        macd_hist_rising = macd_data["hist"].iloc[-1] > macd_data["hist"].iloc[-2] if len(closes) > 1 else False

        if macd_bullish: ma_score += 1
        if macd_hist_rising: ma_score += 0.5

        # RSI
        if rsi > 60: ma_score += 0.5
        elif rsi < 40: ma_score -= 0.5

        # Short-term trend
        if len(closes) >= 5:
            slope = (closes.iloc[-1] - closes.iloc[-5]) / closes.iloc[-5]
        else:
            slope = 0

        strength = ma_score / 7.5 * 100  # Normalize to 0-100

        if ma_score >= 5:
            regime = "strong_uptrend"
        elif ma_score >= 3:
            regime = "uptrend"
        elif ma_score >= 2:
            regime = "sideways_bullish"
        elif ma_score >= 1:
            regime = "sideways"
        elif ma_score >= -1:
            regime = "sideways_bearish"
        elif ma_score >= -2:
            regime = "downtrend"
        else:
            regime = "strong_downtrend"

        return {
            "regime": regime,
            "strength": max(0, min(100, strength)),
            "ma_score": ma_score,
            "price_vs_sma20": (current - sma20) / sma20 * 100,
            "price_vs_sma50": (current - sma50) / sma50 * 100,
            "price_vs_sma200": (current - sma200) / sma200 * 100,
            "rsi": rsi,
            "macd_bullish": macd_bullish,
            "short_term_slope_pct": slope * 100,
        }

    def detect_momentum_regime(self, df: pd.DataFrame) -> str:
        """Detect momentum regime: accelerating, decelerating, flat."""
        if len(df) < 10:
            return "unknown"
        closes = df["Close"]
        rsi = self.compute_rsi(closes)
        rsi_now = rsi.iloc[-1]
        rsi_5d = rsi.iloc[-5] if len(rsi) >= 5 else rsi_now

        macd_data = self.compute_macd(closes)
        hist = macd_data["hist"]
        hist_now = hist.iloc[-1]
        hist_5d = hist.iloc[-5] if len(hist) >= 5 else hist_now

        if rsi_now > rsi_5d and hist_now > hist_5d:
            return "accelerating_bullish"
        elif rsi_now < rsi_5d and hist_now < hist_5d:
            return "accelerating_bearish"
        elif abs(rsi_now - rsi_5d) < 3:
            return "flat"
        elif rsi_now > rsi_5d:
            return "improving"
        else:
            return "decelerating"

    # ─── Trade Levels ─────────────────────────────────────────────────────────

    def compute_trade_levels(self, df: pd.DataFrame, atr_multiplier: float = 1.5) -> Dict[str, Any]:
        """Compute buy zones, trim zones, stop levels."""
        if len(df) < 20:
            return {}

        current = df["Close"].iloc[-1]
        atr = self.compute_atr(df).iloc[-1]
        sr = self.find_support_resistance(df)

        # Buy zones: near support or MA confluence
        sma20 = self.compute_sma(df["Close"], 20).iloc[-1]
        sma50 = self.compute_sma(df["Close"], 50).iloc[-1]
        sma200 = self.compute_sma(df["Close"], 200).iloc[-1] if len(df) >= 200 else sma50 * 0.85
        bb = self.compute_bollinger_bands(df["Close"])

        buy_zones = []
        if sr["support"]:
            buy_zones.append({
                "level": sr["support"][0],
                "type": "key_support",
                "quality": "strong",
            })
        buy_zones.append({
            "level": round(sma20, 2),
            "type": "sma20_bounce",
            "quality": "medium",
        })
        buy_zones.append({
            "level": round(sma50, 2),
            "type": "sma50_support",
            "quality": "strong",
        })
        buy_zones.append({
            "level": round(bb["lower"].iloc[-1], 2),
            "type": "bollinger_lower",
            "quality": "medium",
        })

        # Trim zones: near resistance or extended
        trim_zones = []
        if sr["resistance"]:
            trim_zones.append({
                "level": sr["resistance"][0],
                "type": "key_resistance",
                "quality": "strong",
            })
        trim_zones.append({
            "level": round(current * 1.10, 2),
            "type": "+10pct_target",
            "quality": "medium",
        })
        trim_zones.append({
            "level": round(current * 1.20, 2),
            "type": "+20pct_target",
            "quality": "medium",
        })
        trim_zones.append({
            "level": round(bb["upper"].iloc[-1], 2),
            "type": "bollinger_upper",
            "quality": "medium",
        })

        # Stop loss
        stop_level = current - atr * atr_multiplier
        if sr["support"]:
            stop_level = min(stop_level, sr["support"][0] * 0.98)

        # Risk/reward for long from current
        nearest_resistance = sr["resistance"][0] if sr["resistance"] else current * 1.15
        nearest_support = sr["support"][0] if sr["support"] else current * 0.90
        risk = current - max(stop_level, nearest_support * 0.97)
        reward = nearest_resistance - current
        rr_ratio = reward / risk if risk > 0 else 0

        return {
            "current_price": current,
            "atr": round(atr, 2),
            "atr_pct": round(atr / current * 100, 2),
            "buy_zones": sorted(buy_zones, key=lambda x: x["level"], reverse=True),
            "trim_zones": sorted(trim_zones, key=lambda x: x["level"]),
            "stop_level": round(stop_level, 2),
            "stop_pct": round((current - stop_level) / current * 100, 2),
            "key_support": nearest_support,
            "key_resistance": nearest_resistance,
            "risk_reward": round(rr_ratio, 2),
            "sma20": round(sma20, 2),
            "sma50": round(sma50, 2),
            "sma200": round(sma200, 2),
            "bb_upper": round(bb["upper"].iloc[-1], 2),
            "bb_lower": round(bb["lower"].iloc[-1], 2),
        }

    # ─── Full Snapshot ────────────────────────────────────────────────────────

    def compute_full_snapshot(self, df: pd.DataFrame, timeframe: str = "1d") -> Dict[str, Any]:
        """Compute complete technical analysis snapshot."""
        if df.empty or len(df) < 5:
            return {"error": "Insufficient data", "timeframe": timeframe}

        closes = df["Close"]
        current = closes.iloc[-1]

        # All indicators
        sma20 = self.compute_sma(closes, 20)
        sma50 = self.compute_sma(closes, 50) if len(closes) >= 50 else pd.Series([current] * len(closes))
        sma100 = self.compute_sma(closes, 100) if len(closes) >= 100 else pd.Series([current] * len(closes))
        sma200 = self.compute_sma(closes, 200) if len(closes) >= 200 else pd.Series([current] * len(closes))
        ema9 = self.compute_ema(closes, 9)
        ema21 = self.compute_ema(closes, 21)
        rsi = self.compute_rsi(closes)
        macd_data = self.compute_macd(closes)
        bb = self.compute_bollinger_bands(closes)
        atr = self.compute_atr(df)
        stoch = self.compute_stochastic(df)

        # Volume analysis
        avg_vol = df["Volume"].rolling(20).mean().iloc[-1] if "Volume" in df.columns else 0
        curr_vol = df["Volume"].iloc[-1] if "Volume" in df.columns else 0
        vol_ratio = (curr_vol / avg_vol) if avg_vol > 0 else 1.0

        # Trend and regime
        trend = self.detect_trend_regime(df)
        momentum = self.detect_momentum_regime(df)
        sr = self.find_support_resistance(df)
        levels = self.compute_trade_levels(df)

        # Technical score (0-100)
        tech_score = self._compute_technical_score(
            current, sma20.iloc[-1], sma50.iloc[-1], sma200.iloc[-1],
            rsi.iloc[-1], macd_data["hist"].iloc[-1],
            bb["pct_b"].iloc[-1], vol_ratio
        )

        # Gap analysis
        gap = self._detect_gap(df)

        snapshot = {
            "ticker": "UPST",
            "timeframe": timeframe,
            "timestamp": datetime.utcnow().isoformat(),
            "current_price": round(current, 2),
            # Moving Averages
            "sma_20": round(sma20.iloc[-1], 2),
            "sma_50": round(sma50.iloc[-1], 2),
            "sma_100": round(sma100.iloc[-1], 2),
            "sma_200": round(sma200.iloc[-1], 2),
            "ema_9": round(ema9.iloc[-1], 2),
            "ema_21": round(ema21.iloc[-1], 2),
            # Oscillators
            "rsi_14": round(rsi.iloc[-1], 2),
            "rsi_signal": self._classify_rsi(rsi.iloc[-1]),
            "macd": round(macd_data["macd"].iloc[-1], 4),
            "macd_signal": round(macd_data["signal"].iloc[-1], 4),
            "macd_hist": round(macd_data["hist"].iloc[-1], 4),
            "macd_bullish": bool(macd_data["macd"].iloc[-1] > macd_data["signal"].iloc[-1]),
            "stoch_k": round(stoch["k"].iloc[-1], 2),
            "stoch_d": round(stoch["d"].iloc[-1], 2),
            # Volatility
            "atr_14": round(atr.iloc[-1], 2),
            "atr_pct": round(atr.iloc[-1] / current * 100, 2),
            "bb_upper": round(bb["upper"].iloc[-1], 2),
            "bb_middle": round(bb["middle"].iloc[-1], 2),
            "bb_lower": round(bb["lower"].iloc[-1], 2),
            "bb_pct_b": round(bb["pct_b"].iloc[-1], 3),
            # Volume
            "volume_ratio": round(vol_ratio, 2),
            "avg_volume_20d": int(avg_vol),
            # Trend
            "trend_regime": trend["regime"],
            "trend_strength": trend["strength"],
            "momentum_regime": momentum,
            "price_vs_sma20_pct": round((current - sma20.iloc[-1]) / sma20.iloc[-1] * 100, 2),
            "price_vs_sma50_pct": round((current - sma50.iloc[-1]) / sma50.iloc[-1] * 100, 2),
            "price_vs_sma200_pct": round((current - sma200.iloc[-1]) / sma200.iloc[-1] * 100, 2),
            # S/R
            "support_levels": sr["support"],
            "resistance_levels": sr["resistance"],
            # Trade levels
            "buy_zones": levels.get("buy_zones", []),
            "trim_zones": levels.get("trim_zones", []),
            "stop_level": levels.get("stop_level"),
            "stop_pct": levels.get("stop_pct"),
            "risk_reward": levels.get("risk_reward"),
            # Gap
            "gap": gap,
            # Score
            "technical_score": tech_score,
        }

        # Recent OHLCV for charting (last 100 bars)
        chart_data = df.tail(100).reset_index()
        snapshot["chart_data"] = chart_data.to_dict("records") if not chart_data.empty else []

        return snapshot

    def _classify_rsi(self, rsi: float) -> str:
        if rsi >= 80: return "extremely_overbought"
        elif rsi >= 70: return "overbought"
        elif rsi >= 60: return "bullish"
        elif rsi >= 40: return "neutral"
        elif rsi >= 30: return "bearish"
        elif rsi >= 20: return "oversold"
        else: return "extremely_oversold"

    def _compute_technical_score(self, price: float, sma20: float, sma50: float,
                                  sma200: float, rsi: float, macd_hist: float,
                                  bb_pct: float, vol_ratio: float) -> float:
        """
        Technical Score Formula (0-100):
        - MA Alignment: 35 points
        - RSI Position: 20 points
        - MACD Signal: 20 points
        - BB Position: 15 points
        - Volume Confirmation: 10 points
        """
        score = 0

        # MA Alignment (35 pts)
        if price > sma20: score += 10
        if price > sma50: score += 10
        if price > sma200: score += 10
        if sma20 > sma50: score += 5
        # Max: 35, but we give partial

        # RSI (20 pts)
        if 50 < rsi < 70: score += 20
        elif 45 < rsi <= 50: score += 15
        elif 70 <= rsi < 80: score += 10
        elif 40 < rsi <= 45: score += 10
        elif rsi >= 80: score += 5  # Overbought
        elif 30 < rsi <= 40: score += 5

        # MACD (20 pts)
        if macd_hist > 0: score += 12
        # Increasing histogram = momentum
        score += min(8, abs(macd_hist) * 100)

        # BB (15 pts) - middle of band is ideal for longs
        if 0.3 < bb_pct < 0.7: score += 15
        elif 0.2 < bb_pct <= 0.3 or 0.7 < bb_pct <= 0.8: score += 10
        elif bb_pct > 0: score += 5

        # Volume (10 pts)
        if vol_ratio > 1.5: score += 10
        elif vol_ratio > 1.0: score += 7
        elif vol_ratio > 0.7: score += 4

        return round(min(100, max(0, score)), 1)

    def _detect_gap(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Detect if today opened with a gap."""
        if len(df) < 2:
            return {"type": "none", "size_pct": 0}
        prev_close = df["Close"].iloc[-2]
        today_open = df["Open"].iloc[-1]
        gap_pct = (today_open - prev_close) / prev_close * 100
        if gap_pct > 1: return {"type": "gap_up", "size_pct": round(gap_pct, 2)}
        elif gap_pct < -1: return {"type": "gap_down", "size_pct": round(gap_pct, 2)}
        else: return {"type": "none", "size_pct": round(gap_pct, 2)}

    def get_ohlcv_for_chart(self, df: pd.DataFrame, indicators: bool = True) -> List[Dict]:
        """Format OHLCV with indicators for frontend charting."""
        if df.empty:
            return []

        result_df = df.copy()
        result_df.index = pd.to_datetime(result_df.index)

        if indicators and len(result_df) >= 20:
            result_df["sma20"] = self.compute_sma(result_df["Close"], 20)
            result_df["sma50"] = self.compute_sma(result_df["Close"], 50) if len(result_df) >= 50 else result_df["Close"]
            result_df["sma200"] = self.compute_sma(result_df["Close"], 200) if len(result_df) >= 200 else result_df["Close"]
            result_df["rsi"] = self.compute_rsi(result_df["Close"])
            result_df["vwap"] = self.compute_vwap(result_df)
            bb = self.compute_bollinger_bands(result_df["Close"])
            result_df["bb_upper"] = bb["upper"]
            result_df["bb_lower"] = bb["lower"]

        result_df = result_df.reset_index()
        result_df.columns = [str(c).lower().replace(" ", "_") for c in result_df.columns]

        # Convert timestamps
        if "date" in result_df.columns:
            result_df["date"] = result_df["date"].astype(str)
        elif "datetime" in result_df.columns:
            result_df["datetime"] = result_df["datetime"].astype(str)

        return result_df.fillna(0).to_dict("records")
