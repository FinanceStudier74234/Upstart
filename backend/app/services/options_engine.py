"""
UPST Intelligence Platform - Options Analysis Engine
Analyzes the full options chain: OI, volume, IV, max pain, Greeks, trade setups
"""
import pandas as pd
import numpy as np
from scipy.stats import norm
from datetime import datetime, date
from typing import Dict, List, Optional, Tuple, Any
import logging

logger = logging.getLogger(__name__)


class OptionsEngine:
    """
    Institutional-grade options analytics engine.
    Computes max pain, GEX, IV rank, unusual activity, trade recommendations.
    """

    # ─── Black-Scholes ────────────────────────────────────────────────────────

    def black_scholes(self, S: float, K: float, T: float, r: float, sigma: float, option_type: str = "call") -> Dict[str, float]:
        """
        Black-Scholes option pricing with Greeks.
        S: spot price, K: strike, T: time to expiry (years),
        r: risk-free rate, sigma: implied volatility
        """
        if T <= 0 or sigma <= 0:
            intrinsic = max(S - K, 0) if option_type == "call" else max(K - S, 0)
            return {"price": intrinsic, "delta": 0, "gamma": 0, "theta": 0, "vega": 0}

        d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
        d2 = d1 - sigma * np.sqrt(T)

        if option_type == "call":
            price = S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
            delta = norm.cdf(d1)
        else:
            price = K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)
            delta = norm.cdf(d1) - 1

        gamma = norm.pdf(d1) / (S * sigma * np.sqrt(T))
        theta = (-(S * norm.pdf(d1) * sigma) / (2 * np.sqrt(T))
                 - r * K * np.exp(-r * T) * (norm.cdf(d2) if option_type == "call" else norm.cdf(-d2))) / 365
        vega = S * norm.pdf(d1) * np.sqrt(T) / 100

        return {
            "price": round(price, 4),
            "delta": round(delta, 4),
            "gamma": round(gamma, 6),
            "theta": round(theta, 4),
            "vega": round(vega, 4),
        }

    def time_to_expiry(self, expiration_str: str) -> float:
        """Calculate time to expiry in years."""
        try:
            exp_date = datetime.strptime(expiration_str, "%Y-%m-%d").date()
            days = (exp_date - date.today()).days
            return max(days / 365.0, 0.001)
        except:
            return 0.001

    # ─── Max Pain ─────────────────────────────────────────────────────────────

    def compute_max_pain(self, calls: List[Dict], puts: List[Dict]) -> Dict[str, Any]:
        """
        Max Pain = strike price where combined options loss is minimized.
        Theory: stock tends to drift toward max pain at expiration.
        """
        if not calls and not puts:
            return {"max_pain": None, "pain_by_strike": {}}

        # Collect all strikes
        call_strikes = {c["strike"]: c.get("openInterest", 0) for c in calls if c.get("strike")}
        put_strikes = {p["strike"]: p.get("openInterest", 0) for p in puts if p.get("strike")}
        all_strikes = sorted(set(list(call_strikes.keys()) + list(put_strikes.keys())))

        if not all_strikes:
            return {"max_pain": None, "pain_by_strike": {}}

        pain_values = {}
        for test_price in all_strikes:
            # Loss for call writers
            call_pain = sum(max(test_price - strike, 0) * oi
                           for strike, oi in call_strikes.items())
            # Loss for put writers
            put_pain = sum(max(strike - test_price, 0) * oi
                          for strike, oi in put_strikes.items())
            pain_values[test_price] = call_pain + put_pain

        max_pain_strike = min(pain_values, key=pain_values.get)

        return {
            "max_pain": max_pain_strike,
            "pain_by_strike": pain_values,
            "distance_from_spot_pct": None,  # Will be filled by caller with spot price
        }

    # ─── Put/Call Analysis ────────────────────────────────────────────────────

    def compute_put_call_metrics(self, calls: List[Dict], puts: List[Dict]) -> Dict[str, Any]:
        """Compute put/call ratios, walls, and sentiment."""
        total_call_vol = sum(c.get("volume", 0) or 0 for c in calls)
        total_put_vol = sum(p.get("volume", 0) or 0 for p in puts)
        total_call_oi = sum(c.get("openInterest", 0) or 0 for c in calls)
        total_put_oi = sum(p.get("openInterest", 0) or 0 for p in puts)

        pc_ratio_vol = total_put_vol / max(total_call_vol, 1)
        pc_ratio_oi = total_put_oi / max(total_call_oi, 1)

        # Find call/put walls (highest OI strikes)
        calls_sorted_oi = sorted(calls, key=lambda x: x.get("openInterest", 0) or 0, reverse=True)
        puts_sorted_oi = sorted(puts, key=lambda x: x.get("openInterest", 0) or 0, reverse=True)

        call_wall = calls_sorted_oi[0].get("strike") if calls_sorted_oi else None
        put_wall = puts_sorted_oi[0].get("strike") if puts_sorted_oi else None

        # Top strikes by volume
        calls_sorted_vol = sorted(calls, key=lambda x: x.get("volume", 0) or 0, reverse=True)
        puts_sorted_vol = sorted(puts, key=lambda x: x.get("volume", 0) or 0, reverse=True)

        # Sentiment classification
        if pc_ratio_vol < 0.5:
            sentiment = "strongly_bullish"
        elif pc_ratio_vol < 0.7:
            sentiment = "bullish"
        elif pc_ratio_vol < 0.9:
            sentiment = "mildly_bullish"
        elif pc_ratio_vol < 1.1:
            sentiment = "neutral"
        elif pc_ratio_vol < 1.3:
            sentiment = "mildly_bearish"
        elif pc_ratio_vol < 1.6:
            sentiment = "bearish"
        else:
            sentiment = "strongly_bearish"

        return {
            "total_call_volume": total_call_vol,
            "total_put_volume": total_put_vol,
            "total_call_oi": total_call_oi,
            "total_put_oi": total_put_oi,
            "pc_ratio_volume": round(pc_ratio_vol, 3),
            "pc_ratio_oi": round(pc_ratio_oi, 3),
            "call_wall_strike": call_wall,
            "put_wall_strike": put_wall,
            "top_call_oi_strikes": [c.get("strike") for c in calls_sorted_oi[:3]],
            "top_put_oi_strikes": [p.get("strike") for p in puts_sorted_oi[:3]],
            "top_call_vol_strikes": [c.get("strike") for c in calls_sorted_vol[:3]],
            "top_put_vol_strikes": [p.get("strike") for p in puts_sorted_vol[:3]],
            "options_sentiment": sentiment,
        }

    # ─── IV Analysis ──────────────────────────────────────────────────────────

    def compute_iv_metrics(self, calls: List[Dict], puts: List[Dict], spot: float) -> Dict[str, Any]:
        """Compute IV rank, percentile, skew, and structure."""
        all_ivs = []
        for c in calls:
            iv = c.get("impliedVolatility", 0) or 0
            if 0 < iv < 5:  # Reasonable IV range
                all_ivs.append(("call", c.get("strike"), iv))
        for p in puts:
            iv = p.get("impliedVolatility", 0) or 0
            if 0 < iv < 5:
                all_ivs.append(("put", p.get("strike"), iv))

        if not all_ivs:
            return {"avg_iv": 0, "iv_rank": 50, "iv_skew": 0}

        call_ivs = [iv for t, s, iv in all_ivs if t == "call"]
        put_ivs = [iv for t, s, iv in all_ivs if t == "put"]

        avg_call_iv = np.mean(call_ivs) if call_ivs else 0
        avg_put_iv = np.mean(put_ivs) if put_ivs else 0
        avg_iv = np.mean([iv for _, _, iv in all_ivs])

        # IV Skew: ATM call vs put IV
        atm_strike = round(spot / 5) * 5  # Round to nearest $5
        atm_calls = [iv for t, s, iv in all_ivs if t == "call" and s and abs(s - atm_strike) <= 5]
        atm_puts = [iv for t, s, iv in all_ivs if t == "put" and s and abs(s - atm_strike) <= 5]
        atm_call_iv = np.mean(atm_calls) if atm_calls else avg_call_iv
        atm_put_iv = np.mean(atm_puts) if atm_puts else avg_put_iv
        skew = atm_put_iv - atm_call_iv  # Positive = puts more expensive (fear)

        # IV Rank (simplified - compare to recent range)
        # We use a rough approximation since we don't have 1-year IV history in MVP
        # UPST typical IV range: 60-200%
        iv_52w_low_est = 0.60
        iv_52w_high_est = 2.00
        iv_rank = (avg_iv - iv_52w_low_est) / (iv_52w_high_est - iv_52w_low_est) * 100
        iv_rank = max(0, min(100, iv_rank))

        # Premium buying vs selling signal
        if iv_rank > 70:
            premium_signal = "sell_premium"  # IV high, sell options
        elif iv_rank < 30:
            premium_signal = "buy_premium"  # IV low, buy options
        else:
            premium_signal = "neutral"

        # Expected moves
        em_1w = spot * avg_iv * np.sqrt(5 / 252)  # 5 trading days
        em_1m = spot * avg_iv * np.sqrt(21 / 252)  # 21 trading days

        return {
            "avg_iv": round(avg_iv * 100, 2),  # as percentage
            "avg_call_iv": round(avg_call_iv * 100, 2),
            "avg_put_iv": round(avg_put_iv * 100, 2),
            "atm_call_iv": round(atm_call_iv * 100, 2),
            "atm_put_iv": round(atm_put_iv * 100, 2),
            "iv_skew": round(skew * 100, 2),
            "iv_rank": round(iv_rank, 1),
            "iv_percentile": round(iv_rank, 1),  # Approximated
            "premium_signal": premium_signal,
            "expected_move_1w": round(em_1w, 2),
            "expected_move_1m": round(em_1m, 2),
            "expected_move_1w_pct": round(em_1w / spot * 100, 2),
            "expected_move_1m_pct": round(em_1m / spot * 100, 2),
        }

    # ─── Unusual Activity ─────────────────────────────────────────────────────

    def detect_unusual_activity(self, calls: List[Dict], puts: List[Dict], spot: float) -> List[Dict]:
        """Detect unusual options activity based on volume/OI ratio."""
        unusual = []

        all_contracts = [(c, "call") for c in calls] + [(p, "put") for p in puts]

        for contract, opt_type in all_contracts:
            volume = contract.get("volume", 0) or 0
            oi = contract.get("openInterest", 0) or 0
            strike = contract.get("strike", 0) or 0
            iv = (contract.get("impliedVolatility", 0) or 0) * 100
            expiration = contract.get("expiration", "")

            if oi == 0 or volume == 0:
                continue

            vol_oi_ratio = volume / oi
            moneyness = (strike - spot) / spot * 100

            # Flag unusual if: vol/OI > 0.5 AND volume > 500 AND OI > 100
            if vol_oi_ratio > 0.5 and volume > 500 and oi > 100:
                # Estimate premium spent
                mark = contract.get("lastPrice", 0) or 0
                premium_spent = mark * volume * 100  # Each contract = 100 shares

                unusual.append({
                    "type": opt_type,
                    "strike": strike,
                    "expiration": expiration,
                    "volume": volume,
                    "open_interest": oi,
                    "vol_oi_ratio": round(vol_oi_ratio, 2),
                    "implied_volatility": round(iv, 1),
                    "moneyness_pct": round(moneyness, 1),
                    "premium_spent": round(premium_spent, 0),
                    "mark": mark,
                    "signal": "bullish" if opt_type == "call" else "bearish",
                    "conviction": "high" if vol_oi_ratio > 1.0 and volume > 2000 else "medium",
                })

        # Sort by volume
        unusual.sort(key=lambda x: x.get("volume", 0), reverse=True)
        return unusual[:15]

    # ─── Gamma Exposure ───────────────────────────────────────────────────────

    def compute_gamma_exposure(self, calls: List[Dict], puts: List[Dict], spot: float) -> Dict[str, Any]:
        """
        Estimate dealer Gamma Exposure (GEX).
        Positive GEX: dealers long gamma, acts as stabilizer.
        Negative GEX: dealers short gamma, amplifies moves.
        """
        r = 0.05
        total_call_gex = 0
        total_put_gex = 0
        gex_by_strike: Dict[float, float] = {}

        for contract in calls:
            strike = contract.get("strike", 0) or 0
            oi = contract.get("openInterest", 0) or 0
            iv = contract.get("impliedVolatility", 0) or 0
            if strike and oi and iv and 0 < iv < 5:
                T = self.time_to_expiry(contract.get("expiration", ""))
                greeks = self.black_scholes(spot, strike, T, r, iv, "call")
                gamma = greeks["gamma"]
                gex = gamma * oi * 100 * spot
                total_call_gex += gex
                gex_by_strike[strike] = gex_by_strike.get(strike, 0) + gex

        for contract in puts:
            strike = contract.get("strike", 0) or 0
            oi = contract.get("openInterest", 0) or 0
            iv = contract.get("impliedVolatility", 0) or 0
            if strike and oi and iv and 0 < iv < 5:
                T = self.time_to_expiry(contract.get("expiration", ""))
                greeks = self.black_scholes(spot, strike, T, r, iv, "put")
                gamma = greeks["gamma"]
                gex = -gamma * oi * 100 * spot  # Negative for puts (market makers are long puts)
                total_put_gex += gex
                gex_by_strike[strike] = gex_by_strike.get(strike, 0) + gex

        net_gex = total_call_gex + total_put_gex

        # Find flip point (where GEX changes sign)
        flip_point = None
        sorted_strikes = sorted(gex_by_strike.keys())
        for i in range(len(sorted_strikes) - 1):
            if gex_by_strike[sorted_strikes[i]] * gex_by_strike[sorted_strikes[i+1]] < 0:
                flip_point = (sorted_strikes[i] + sorted_strikes[i+1]) / 2
                break

        return {
            "net_gex": round(net_gex, 0),
            "call_gex": round(total_call_gex, 0),
            "put_gex": round(total_put_gex, 0),
            "gex_by_strike": {str(k): round(v, 0) for k, v in sorted(gex_by_strike.items())},
            "gex_flip_point": flip_point,
            "dealer_positioning": "long_gamma" if net_gex > 0 else "short_gamma",
            "market_stabilizing": net_gex > 0,
        }

    # ─── Trade Recommendations ────────────────────────────────────────────────

    def generate_options_trades(self, calls: List[Dict], puts: List[Dict],
                                spot: float, trend: str, days_to_event: int = 30) -> Dict[str, Any]:
        """Generate specific options trade recommendations."""
        recommendations = {
            "best_calls": [],
            "best_puts": [],
            "best_bull_spreads": [],
            "best_bear_spreads": [],
            "high_risk_reward": [],
            "safer_setups": [],
        }

        r = 0.05

        # Filter liquid options
        liquid_calls = [c for c in calls if (c.get("openInterest", 0) or 0) > 50
                       and (c.get("volume", 0) or 0) > 10
                       and (c.get("impliedVolatility", 0) or 0) > 0]
        liquid_puts = [p for p in puts if (p.get("openInterest", 0) or 0) > 50
                      and (p.get("volume", 0) or 0) > 10
                      and (p.get("impliedVolatility", 0) or 0) > 0]

        # Near-term calls (bullish)
        for call in liquid_calls[:20]:
            strike = call.get("strike", 0) or 0
            exp = call.get("expiration", "")
            T = self.time_to_expiry(exp)
            iv = call.get("impliedVolatility", 0) or 0
            if not (strike and exp and 0 < iv < 5 and T > 0):
                continue

            greeks = self.black_scholes(spot, strike, T, r, iv, "call")
            mark = call.get("lastPrice", 0) or (call.get("bid", 0) + call.get("ask", 0)) / 2

            if mark <= 0:
                continue

            # Breakeven
            breakeven = strike + mark
            breakeven_pct = (breakeven - spot) / spot * 100

            # Max gain (theoretical) at 2x move up
            theoretical_gain = max(spot * 1.2 - strike, 0) - mark
            max_gain_pct = theoretical_gain / mark * 100 if mark > 0 else 0

            # Probability of profit (approx using delta as proxy)
            prob_profit = abs(greeks["delta"]) * 100

            moneyness = (strike - spot) / spot * 100

            trade = {
                "type": "long_call",
                "strike": strike,
                "expiration": exp,
                "mark": round(mark, 2),
                "breakeven": round(breakeven, 2),
                "breakeven_pct_move": round(breakeven_pct, 2),
                "delta": greeks["delta"],
                "gamma": greeks["gamma"],
                "theta_per_day": greeks["theta"],
                "iv_pct": round(iv * 100, 1),
                "moneyness_pct": round(moneyness, 1),
                "prob_profit": round(prob_profit, 1),
                "max_loss_pct": 100,  # Long option = lose premium
                "max_gain_pct": round(max_gain_pct, 1),
                "risk_per_contract": round(mark * 100, 0),
                "days_to_expiry": int(T * 365),
                "conviction": "high" if (0.3 <= abs(greeks["delta"]) <= 0.6) else "speculative",
            }
            recommendations["best_calls"].append(trade)

        # Near-term puts (bearish / hedge)
        for put in liquid_puts[:20]:
            strike = put.get("strike", 0) or 0
            exp = put.get("expiration", "")
            T = self.time_to_expiry(exp)
            iv = put.get("impliedVolatility", 0) or 0
            if not (strike and exp and 0 < iv < 5 and T > 0):
                continue

            greeks = self.black_scholes(spot, strike, T, r, iv, "put")
            mark = put.get("lastPrice", 0) or (put.get("bid", 0) + put.get("ask", 0)) / 2

            if mark <= 0:
                continue

            breakeven = strike - mark
            breakeven_pct = (spot - breakeven) / spot * 100

            moneyness = (spot - strike) / spot * 100

            trade = {
                "type": "long_put",
                "strike": strike,
                "expiration": exp,
                "mark": round(mark, 2),
                "breakeven": round(breakeven, 2),
                "breakeven_pct_move": round(breakeven_pct, 2),
                "delta": greeks["delta"],
                "gamma": greeks["gamma"],
                "theta_per_day": greeks["theta"],
                "iv_pct": round(iv * 100, 1),
                "moneyness_pct": round(moneyness, 1),
                "prob_profit": round(abs(greeks["delta"]) * 100, 1),
                "max_loss_pct": 100,
                "days_to_expiry": int(T * 365),
                "risk_per_contract": round(mark * 100, 0),
                "conviction": "high" if (0.3 <= abs(greeks["delta"]) <= 0.6) else "speculative",
            }
            recommendations["best_puts"].append(trade)

        # Sort by conviction and proximity to ATM
        recommendations["best_calls"] = sorted(
            recommendations["best_calls"],
            key=lambda x: (x["conviction"] == "high", -abs(x["moneyness_pct"]))
        )[:5]
        recommendations["best_puts"] = sorted(
            recommendations["best_puts"],
            key=lambda x: (x["conviction"] == "high", -abs(x["moneyness_pct"]))
        )[:5]

        # Bull call spreads
        recommendations["best_bull_spreads"] = self._build_bull_spreads(
            liquid_calls, spot, r
        )[:3]

        # Bear put spreads
        recommendations["best_bear_spreads"] = self._build_bear_spreads(
            liquid_puts, spot, r
        )[:3]

        return recommendations

    def _build_bull_spreads(self, calls: List[Dict], spot: float, r: float) -> List[Dict]:
        """Generate bull call spread recommendations."""
        spreads = []
        sorted_calls = sorted(calls, key=lambda x: x.get("strike", 0))

        for i, long_call in enumerate(sorted_calls):
            for short_call in sorted_calls[i+1:i+4]:
                long_strike = long_call.get("strike", 0)
                short_strike = short_call.get("strike", 0)
                if not (long_strike and short_strike and short_strike > long_strike):
                    continue
                if short_strike - long_strike > spot * 0.15:  # Max 15% wide
                    continue

                long_iv = long_call.get("impliedVolatility", 0) or 0
                short_iv = short_call.get("impliedVolatility", 0) or 0
                T = self.time_to_expiry(long_call.get("expiration", ""))

                if not (0 < long_iv < 5 and 0 < short_iv < 5 and T > 0):
                    continue

                long_price = long_call.get("lastPrice", 0) or 0
                short_price = short_call.get("lastPrice", 0) or 0

                if long_price <= 0:
                    continue

                net_debit = long_price - short_price
                if net_debit <= 0:
                    continue

                max_profit = short_strike - long_strike - net_debit
                max_loss = net_debit
                rr = max_profit / max_loss if max_loss > 0 else 0

                if rr < 0.5:  # Skip unfavorable R/R
                    continue

                spreads.append({
                    "type": "bull_call_spread",
                    "long_strike": long_strike,
                    "short_strike": short_strike,
                    "expiration": long_call.get("expiration", ""),
                    "net_debit": round(net_debit * 100, 0),
                    "max_profit": round(max_profit * 100, 0),
                    "max_loss": round(max_loss * 100, 0),
                    "risk_reward": round(rr, 2),
                    "breakeven": round(long_strike + net_debit, 2),
                    "breakeven_pct": round((long_strike + net_debit - spot) / spot * 100, 2),
                    "days_to_expiry": int(T * 365),
                })

        spreads.sort(key=lambda x: x["risk_reward"], reverse=True)
        return spreads

    def _build_bear_spreads(self, puts: List[Dict], spot: float, r: float) -> List[Dict]:
        """Generate bear put spread recommendations."""
        spreads = []
        sorted_puts = sorted(puts, key=lambda x: x.get("strike", 0), reverse=True)

        for i, long_put in enumerate(sorted_puts):
            for short_put in sorted_puts[i+1:i+4]:
                long_strike = long_put.get("strike", 0)
                short_strike = short_put.get("strike", 0)
                if not (long_strike and short_strike and long_strike > short_strike):
                    continue
                if long_strike - short_strike > spot * 0.15:
                    continue

                long_price = long_put.get("lastPrice", 0) or 0
                short_price = short_put.get("lastPrice", 0) or 0
                net_debit = long_price - short_price

                if net_debit <= 0:
                    continue

                max_profit = long_strike - short_strike - net_debit
                max_loss = net_debit
                rr = max_profit / max_loss if max_loss > 0 else 0
                T = self.time_to_expiry(long_put.get("expiration", ""))

                if rr < 0.5:
                    continue

                spreads.append({
                    "type": "bear_put_spread",
                    "long_strike": long_strike,
                    "short_strike": short_strike,
                    "expiration": long_put.get("expiration", ""),
                    "net_debit": round(net_debit * 100, 0),
                    "max_profit": round(max_profit * 100, 0),
                    "max_loss": round(max_loss * 100, 0),
                    "risk_reward": round(rr, 2),
                    "breakeven": round(long_strike - net_debit, 2),
                    "breakeven_pct": round((spot - (long_strike - net_debit)) / spot * 100, 2),
                    "days_to_expiry": int(T * 365),
                })

        spreads.sort(key=lambda x: x["risk_reward"], reverse=True)
        return spreads

    # ─── Full Options Snapshot ────────────────────────────────────────────────

    def compute_full_snapshot(self, options_data: Dict, spot: float, trend_regime: str = "neutral") -> Dict[str, Any]:
        """Compute complete options intelligence snapshot."""
        calls = options_data.get("calls", [])
        puts = options_data.get("puts", [])
        expirations = options_data.get("expirations", [])

        if not calls and not puts:
            return {
                "error": "No options data available",
                "spot": spot,
                "timestamp": datetime.utcnow().isoformat(),
            }

        pc_metrics = self.compute_put_call_metrics(calls, puts)
        iv_metrics = self.compute_iv_metrics(calls, puts, spot)
        max_pain_data = self.compute_max_pain(calls, puts)
        unusual = self.detect_unusual_activity(calls, puts, spot)
        gex = self.compute_gamma_exposure(calls, puts, spot)
        trades = self.generate_options_trades(calls, puts, spot, trend_regime)

        if max_pain_data.get("max_pain"):
            max_pain_data["distance_from_spot_pct"] = round(
                (max_pain_data["max_pain"] - spot) / spot * 100, 2
            )

        # Options Score (0-100)
        options_score = self._compute_options_score(
            pc_metrics, iv_metrics, unusual, gex, trend_regime
        )

        # OI heatmap by strike
        oi_heatmap = self._build_oi_heatmap(calls, puts, spot)

        return {
            "spot": spot,
            "expirations": expirations[:10],
            "put_call_metrics": pc_metrics,
            "iv_metrics": iv_metrics,
            "max_pain": max_pain_data,
            "unusual_activity": unusual,
            "gamma_exposure": gex,
            "trade_recommendations": trades,
            "options_score": options_score,
            "oi_heatmap": oi_heatmap,
            "flow_bias": self._determine_flow_bias(pc_metrics, unusual, gex),
            "squeeze_risk": self._assess_squeeze_risk(gex, pc_metrics),
            "timestamp": datetime.utcnow().isoformat(),
            "data_source": "yfinance",
        }

    def _compute_options_score(self, pc_metrics: Dict, iv_metrics: Dict,
                                unusual: List, gex: Dict, trend: str) -> float:
        """
        Options Sentiment Score (0-100):
        - Put/Call Ratio: 30 points
        - Unusual Activity: 25 points
        - IV Environment: 20 points
        - Gamma Exposure: 15 points
        - Flow Bias: 10 points
        """
        score = 50  # Start neutral

        # P/C Ratio (30 pts)
        pc = pc_metrics.get("pc_ratio_volume", 1.0)
        if pc < 0.5: score += 25
        elif pc < 0.7: score += 15
        elif pc < 0.9: score += 8
        elif pc < 1.1: score += 0
        elif pc < 1.3: score -= 8
        elif pc < 1.6: score -= 15
        else: score -= 25

        # Unusual Activity (25 pts)
        bull_unusual = sum(1 for u in unusual if u.get("signal") == "bullish")
        bear_unusual = sum(1 for u in unusual if u.get("signal") == "bearish")
        unusual_score = (bull_unusual - bear_unusual) * 5
        score += max(-20, min(20, unusual_score))

        # GEX (15 pts)
        if gex.get("market_stabilizing"):
            score += 10
        else:
            score -= 5

        return round(max(0, min(100, score)), 1)

    def _determine_flow_bias(self, pc_metrics: Dict, unusual: List, gex: Dict) -> str:
        """Determine overall options flow bias."""
        bull_signals = 0
        bear_signals = 0

        pc = pc_metrics.get("pc_ratio_volume", 1.0)
        if pc < 0.8: bull_signals += 2
        elif pc > 1.2: bear_signals += 2

        for u in unusual[:5]:
            if u.get("signal") == "bullish": bull_signals += 1
            elif u.get("signal") == "bearish": bear_signals += 1

        if gex.get("market_stabilizing"): bull_signals += 1
        else: bear_signals += 1

        if bull_signals > bear_signals + 1: return "bullish"
        elif bear_signals > bull_signals + 1: return "bearish"
        else: return "neutral"

    def _assess_squeeze_risk(self, gex: Dict, pc_metrics: Dict) -> Dict[str, Any]:
        """Assess short squeeze potential."""
        pc_oi = pc_metrics.get("pc_ratio_oi", 1.0)
        dealer_positioning = gex.get("dealer_positioning", "")
        net_gex = abs(gex.get("net_gex", 0))

        squeeze_score = 0
        if pc_oi > 1.5: squeeze_score += 30  # Heavy put OI = fuel for squeeze
        elif pc_oi > 1.2: squeeze_score += 15

        if dealer_positioning == "short_gamma": squeeze_score += 40  # Dealers forced to buy
        elif dealer_positioning == "long_gamma": squeeze_score -= 10

        squeeze_level = "extreme" if squeeze_score > 60 else \
                       "high" if squeeze_score > 40 else \
                       "moderate" if squeeze_score > 20 else "low"

        return {
            "squeeze_score": squeeze_score,
            "squeeze_level": squeeze_level,
            "conditions": {
                "put_heavy_oi": pc_oi > 1.2,
                "dealer_short_gamma": dealer_positioning == "short_gamma",
            }
        }

    def _build_oi_heatmap(self, calls: List[Dict], puts: List[Dict], spot: float) -> List[Dict]:
        """Build strike-level OI heatmap data."""
        heatmap: Dict[float, Dict] = {}

        for c in calls:
            strike = c.get("strike", 0)
            if strike:
                if strike not in heatmap:
                    heatmap[strike] = {"strike": strike, "call_oi": 0, "put_oi": 0,
                                      "call_vol": 0, "put_vol": 0, "call_iv": 0, "put_iv": 0}
                heatmap[strike]["call_oi"] += c.get("openInterest", 0) or 0
                heatmap[strike]["call_vol"] += c.get("volume", 0) or 0
                heatmap[strike]["call_iv"] = (c.get("impliedVolatility", 0) or 0) * 100

        for p in puts:
            strike = p.get("strike", 0)
            if strike:
                if strike not in heatmap:
                    heatmap[strike] = {"strike": strike, "call_oi": 0, "put_oi": 0,
                                      "call_vol": 0, "put_vol": 0, "call_iv": 0, "put_iv": 0}
                heatmap[strike]["put_oi"] += p.get("openInterest", 0) or 0
                heatmap[strike]["put_vol"] += p.get("volume", 0) or 0
                heatmap[strike]["put_iv"] = (p.get("impliedVolatility", 0) or 0) * 100

        # Only return strikes within 30% of spot
        result = [v for k, v in heatmap.items()
                 if abs(k - spot) / spot < 0.30]
        result.sort(key=lambda x: x["strike"])
        return result
