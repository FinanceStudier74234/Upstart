"""
UPST Intelligence Platform - Trade Decision Engine
Rules-based + probability-weighted decision system producing specific trade recommendations.
"""
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class DecisionEngine:
    """
    Institutional-grade trade decision engine.
    Produces: action, conviction, entry/target/stop levels, rationale.
    """

    # ─── Decision Logic ───────────────────────────────────────────────────────

    def generate_decision(self, intelligence_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Main decision function. Evaluates all signals and produces trading recommendation.

        Logic Flow:
        1. Assess overall environment (macro + credit)
        2. Evaluate fundamental case (funding + origination + valuation)
        3. Evaluate technical structure
        4. Evaluate options positioning
        5. Synthesize into action + conviction
        6. Generate specific price levels
        """
        scores = intelligence_data.get("scores", {})
        technical = intelligence_data.get("technical", {})
        options = intelligence_data.get("options", {})
        fundamentals = intelligence_data.get("fundamentals", {})
        composite = intelligence_data.get("composite", {})

        # Extract key values
        composite_score = composite.get("score", 50)
        composite_rec = composite.get("recommendation", "hold")
        confidence = composite.get("confidence", "low")

        tech_score = scores.get("technical_strength", 50)
        funding_score = scores.get("funding_strength", 50)
        valuation_score = scores.get("valuation_attractiveness", 50)
        macro_score = scores.get("macro_pressure", 50)
        options_score = scores.get("options_sentiment", 50)
        origination_score = scores.get("origination_momentum", 50)
        credit_score = scores.get("credit_stress", 50)

        trend_regime = technical.get("trend_regime", "sideways")
        current_price = technical.get("current_price", 0)
        rsi = technical.get("rsi_14", 50)
        atr = technical.get("atr_14", 0)
        bb_pct_b = technical.get("bb_pct_b", 0.5)
        support_levels = technical.get("support_levels", [])
        resistance_levels = technical.get("resistance_levels", [])

        pc_ratio = options.get("put_call_metrics", {}).get("pc_ratio_volume", 1.0)
        iv_metrics = options.get("iv_metrics", {})
        max_pain = options.get("max_pain", {}).get("max_pain")
        flow_bias = options.get("flow_bias", "neutral")

        # ─── Phase 1: Market Regime Assessment ───
        regime_signal = self._assess_regime(
            trend_regime, macro_score, credit_score, tech_score
        )

        # ─── Phase 2: Fundamental Case Assessment ───
        fundamental_signal = self._assess_fundamentals(
            funding_score, origination_score, valuation_score
        )

        # ─── Phase 3: Technical Assessment ───
        technical_signal = self._assess_technical(
            trend_regime, rsi, bb_pct_b, tech_score
        )

        # ─── Phase 4: Options Assessment ───
        options_signal = self._assess_options(
            pc_ratio, flow_bias, options_score, iv_metrics
        )

        # ─── Phase 5: Synthesize ───
        action, conviction, rationale = self._synthesize(
            regime_signal, fundamental_signal, technical_signal,
            options_signal, composite_score, composite_rec
        )

        # ─── Phase 6: Price Levels ───
        price_levels = self._compute_price_levels(
            current_price, atr, support_levels, resistance_levels,
            max_pain, technical.get("buy_zones", []),
            technical.get("trim_zones", [])
        )

        # ─── Phase 7: Options Trade Setups ───
        options_setups = self._generate_options_context(
            action, conviction, current_price, iv_metrics,
            options.get("trade_recommendations", {})
        )

        # ─── Phase 8: Special Conditions ───
        special_conditions = self._check_special_conditions(
            rsi, bb_pct_b, pc_ratio, funding_score, credit_score
        )

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "conviction": conviction,
            "confidence": confidence,
            "composite_score": composite_score,
            "recommendation_summary": self._summarize(action, conviction, composite_score),
            "rationale": rationale,
            "price_levels": price_levels,
            "options_context": options_setups,
            "special_conditions": special_conditions,
            "signals": {
                "regime": regime_signal,
                "fundamental": fundamental_signal,
                "technical": technical_signal,
                "options": options_signal,
            },
            "sub_scores": scores,
        }

    def _assess_regime(self, trend: str, macro: float, credit: float, tech: float) -> Dict:
        """Assess overall market regime for UPST."""
        bullish_count = 0
        bearish_count = 0
        reasons = []

        if trend in ["strong_uptrend", "uptrend"]:
            bullish_count += 2
            reasons.append("Technical trend is bullish")
        elif trend in ["downtrend", "strong_downtrend"]:
            bearish_count += 2
            reasons.append("Technical trend is bearish")

        if macro >= 65:
            bullish_count += 1
            reasons.append("Macro environment supportive")
        elif macro <= 35:
            bearish_count += 1
            reasons.append("Macro headwinds present")

        if credit >= 65:
            bullish_count += 1
            reasons.append("Credit conditions healthy")
        elif credit <= 35:
            bearish_count += 1
            reasons.append("Credit stress elevated")

        signal = "bullish" if bullish_count > bearish_count else \
                 "bearish" if bearish_count > bullish_count else "neutral"

        return {"signal": signal, "score": macro * 0.5 + credit * 0.5, "reasons": reasons}

    def _assess_fundamentals(self, funding: float, origination: float, valuation: float) -> Dict:
        """Assess fundamental case."""
        fundamental_score = funding * 0.4 + origination * 0.3 + valuation * 0.3
        reasons = []

        if funding >= 70:
            reasons.append(f"Funding environment strong ({funding:.0f}/100)")
        elif funding <= 40:
            reasons.append(f"Funding concerns present ({funding:.0f}/100)")

        if origination >= 65:
            reasons.append("Origination momentum positive")
        elif origination <= 40:
            reasons.append("Origination momentum weak")

        if valuation >= 65:
            reasons.append("Valuation attractive relative to growth")
        elif valuation <= 35:
            reasons.append("Valuation stretched")

        signal = "bullish" if fundamental_score >= 60 else \
                 "bearish" if fundamental_score <= 40 else "neutral"

        return {"signal": signal, "score": fundamental_score, "reasons": reasons}

    def _assess_technical(self, trend: str, rsi: float, bb_pct: float, tech_score: float) -> Dict:
        """Assess technical setup."""
        reasons = []

        # RSI context
        if rsi < 30:
            reasons.append(f"RSI oversold ({rsi:.0f}) - potential bounce")
            signal_boost = "bullish"
        elif rsi > 75:
            reasons.append(f"RSI overbought ({rsi:.0f}) - consider trimming")
            signal_boost = "bearish"
        elif 45 <= rsi <= 65:
            reasons.append(f"RSI healthy zone ({rsi:.0f})")
            signal_boost = "bullish"
        else:
            signal_boost = "neutral"

        # Bollinger Band context
        if bb_pct < 0.2:
            reasons.append("Price near lower Bollinger Band - potential support")
        elif bb_pct > 0.8:
            reasons.append("Price near upper Bollinger Band - potential resistance")

        # Trend
        if trend in ["strong_uptrend", "uptrend"]:
            reasons.append(f"Trend regime: {trend.replace('_', ' ')}")

        signal = "bullish" if tech_score >= 60 else \
                 "bearish" if tech_score <= 40 else "neutral"

        return {"signal": signal, "score": tech_score, "reasons": reasons, "rsi": rsi}

    def _assess_options(self, pc_ratio: float, flow_bias: str, options_score: float,
                         iv_metrics: Dict) -> Dict:
        """Assess options market signals."""
        reasons = []

        if pc_ratio < 0.7:
            reasons.append(f"Put/call ratio bullish ({pc_ratio:.2f})")
        elif pc_ratio > 1.3:
            reasons.append(f"Put/call ratio bearish ({pc_ratio:.2f})")

        iv_rank = iv_metrics.get("iv_rank", 50)
        if iv_rank > 70:
            reasons.append(f"IV rank high ({iv_rank:.0f}%) - premium expensive, favor selling")
        elif iv_rank < 30:
            reasons.append(f"IV rank low ({iv_rank:.0f}%) - premium cheap, favor buying")

        premium_signal = iv_metrics.get("premium_signal", "neutral")
        if premium_signal == "buy_premium":
            reasons.append("IV low - opportunistic to buy calls/puts")
        elif premium_signal == "sell_premium":
            reasons.append("IV elevated - consider spreads over naked options")

        if flow_bias == "bullish":
            reasons.append("Options flow showing institutional bullish positioning")
        elif flow_bias == "bearish":
            reasons.append("Options flow showing bearish/defensive positioning")

        signal = "bullish" if flow_bias in ["bullish"] or options_score >= 65 else \
                 "bearish" if flow_bias == "bearish" or options_score <= 35 else "neutral"

        return {"signal": signal, "score": options_score, "reasons": reasons, "flow_bias": flow_bias}

    def _synthesize(self, regime: Dict, fundamental: Dict, technical: Dict,
                     options: Dict, composite: float, rec: str) -> Tuple[str, str, List[str]]:
        """Synthesize all signals into final action and conviction."""

        # Count bullish/bearish signals
        signals = [regime["signal"], fundamental["signal"], technical["signal"], options["signal"]]
        bullish = signals.count("bullish")
        bearish = signals.count("bearish")
        neutral = signals.count("neutral")

        # Determine action
        if composite >= 75 and bullish >= 3:
            action = "strong_buy"
            conviction = "high"
        elif composite >= 65 and bullish >= 2:
            action = "buy"
            conviction = "high" if bullish >= 3 else "medium"
        elif composite >= 55 and bullish >= 1:
            action = "buy_on_pullback"
            conviction = "medium"
        elif composite >= 50:
            action = "hold"
            conviction = "medium"
        elif composite >= 40 and bearish >= 2:
            action = "reduce"
            conviction = "medium"
        elif composite >= 30 and bearish >= 3:
            action = "sell"
            conviction = "high"
        elif bearish >= 3:
            action = "avoid"
            conviction = "high"
        else:
            action = rec  # Fall back to score-based rec
            conviction = "low"

        # Build rationale
        rationale = []
        for sig_dict in [regime, fundamental, technical, options]:
            rationale.extend(sig_dict.get("reasons", []))

        # Add composite summary
        rationale.insert(0, f"Composite opportunity score: {composite:.0f}/100 ({self._score_label(composite)})")
        rationale.insert(1, f"Signal alignment: {bullish} bullish, {bearish} bearish, {neutral} neutral")

        return action, conviction, rationale[:10]  # Limit to top 10 reasons

    def _score_label(self, score: float) -> str:
        if score >= 75: return "strong opportunity"
        elif score >= 60: return "good opportunity"
        elif score >= 50: return "moderate"
        elif score >= 40: return "below average"
        else: return "weak opportunity"

    # ─── Price Levels ─────────────────────────────────────────────────────────

    def _compute_price_levels(self, price: float, atr: float,
                               supports: List[float], resistances: List[float],
                               max_pain: Optional[float],
                               buy_zones: List[Dict], trim_zones: List[Dict]) -> Dict[str, Any]:
        """Generate specific price levels for execution."""
        if not price:
            return {}

        atr = atr or price * 0.05

        # Entry levels
        primary_entry = price  # Current price (market)
        pullback_entry = supports[0] if supports else price * 0.93
        deep_pullback = supports[1] if len(supports) > 1 else price * 0.88

        # Targets
        near_target = resistances[0] if resistances else price * 1.10
        mid_target = resistances[1] if len(resistances) > 1 else price * 1.20
        bull_target = price * 1.35

        # Stop loss
        stop_aggressive = price - atr * 1.5
        stop_standard = price - atr * 2.5
        stop_below_support = (supports[0] * 0.97) if supports else price * 0.90

        # Risk/Reward
        rr_near = (near_target - price) / max(price - stop_standard, 0.01)
        rr_mid = (mid_target - price) / max(price - stop_standard, 0.01)

        # Accumulation range
        accum_low = supports[1] if len(supports) > 1 else price * 0.85
        accum_high = supports[0] if supports else price * 0.95

        return {
            "current_price": round(price, 2),
            "entry": {
                "immediate": round(primary_entry, 2),
                "pullback_entry": round(pullback_entry, 2),
                "deep_pullback_entry": round(deep_pullback, 2),
                "accumulation_range": [round(accum_low, 2), round(accum_high, 2)],
            },
            "targets": {
                "near_term": round(near_target, 2),
                "mid_term": round(mid_target, 2),
                "bull_case": round(bull_target, 2),
                "max_pain_magnet": round(max_pain, 2) if max_pain else None,
            },
            "exits": {
                "trim_zone_1": round(near_target, 2),
                "trim_zone_2": round(mid_target, 2),
                "full_exit": round(bull_target, 2),
            },
            "risk_management": {
                "stop_aggressive": round(stop_aggressive, 2),
                "stop_standard": round(stop_standard, 2),
                "stop_below_support": round(stop_below_support, 2),
                "atr": round(atr, 2),
                "atr_pct": round(atr / price * 100, 2),
            },
            "risk_reward": {
                "to_near_target": round(rr_near, 2),
                "to_mid_target": round(rr_mid, 2),
            },
        }

    # ─── Options Context ──────────────────────────────────────────────────────

    def _generate_options_context(self, action: str, conviction: str,
                                   price: float, iv_metrics: Dict,
                                   trade_recs: Dict) -> Dict[str, Any]:
        """Generate options strategy context based on directional action."""
        iv_rank = iv_metrics.get("iv_rank", 50)
        em_1m = iv_metrics.get("expected_move_1m", 0)
        em_1m_pct = iv_metrics.get("expected_move_1m_pct", 0)
        premium_signal = iv_metrics.get("premium_signal", "neutral")

        # Strategy based on action + IV
        if action in ["strong_buy", "buy"]:
            if iv_rank < 40:
                strategy = "Buy OTM calls or call spreads. IV cheap, favorable to buy premium."
                preferred = "long_calls"
            elif iv_rank < 65:
                strategy = "Buy ATM or slight OTM calls. IV moderate, balanced approach."
                preferred = "long_calls_or_spreads"
            else:
                strategy = "IV elevated. Prefer bull call spreads to reduce premium cost."
                preferred = "bull_call_spreads"
        elif action == "buy_on_pullback":
            strategy = "Wait for pullback. Use cash-secured puts at target entry to generate income while waiting."
            preferred = "cash_secured_puts"
        elif action == "hold":
            if iv_rank > 60:
                strategy = "Consider covered calls to enhance income while holding."
                preferred = "covered_calls"
            else:
                strategy = "Hold position. Buy protective puts if concerned about downside."
                preferred = "protective_puts"
        elif action in ["reduce", "sell"]:
            if iv_rank < 40:
                strategy = "Buy protective puts or put spreads as hedge. IV cheap, favorable."
                preferred = "long_puts"
            else:
                strategy = "IV elevated. Bear put spreads or collar strategies for downside protection."
                preferred = "bear_put_spreads"
        else:
            strategy = "No clear directional edge. Avoid directional options. Consider straddle if big move expected."
            preferred = "neutral_strategies"

        best_calls = trade_recs.get("best_calls", [])[:3]
        best_puts = trade_recs.get("best_puts", [])[:3]
        spreads = (trade_recs.get("best_bull_spreads", [])[:2] if action in ["strong_buy", "buy"]
                   else trade_recs.get("best_bear_spreads", [])[:2])

        return {
            "directional_strategy": strategy,
            "preferred_structure": preferred,
            "iv_environment": {
                "rank": iv_rank,
                "signal": premium_signal,
                "expected_move_1m": em_1m,
                "expected_move_1m_pct": em_1m_pct,
            },
            "best_calls": best_calls,
            "best_puts": best_puts,
            "recommended_spreads": spreads,
            "notes": self._options_notes(action, iv_rank, em_1m_pct),
        }

    def _options_notes(self, action: str, iv_rank: float, em_1m_pct: float) -> List[str]:
        notes = []
        if iv_rank > 75:
            notes.append("High IV: Options are expensive. Spreads offer better risk-adjusted exposure.")
        if iv_rank < 25:
            notes.append("Low IV: Favorable to buy premium. Long calls/puts offer good value.")
        if em_1m_pct > 20:
            notes.append(f"Market implies ±{em_1m_pct:.1f}% move in 30 days. Size positions accordingly.")
        if action == "strong_buy":
            notes.append("High conviction: Consider scaling into position across 2-3 expiration cycles.")
        return notes

    # ─── Special Conditions ───────────────────────────────────────────────────

    def _check_special_conditions(self, rsi: float, bb_pct: float, pc_ratio: float,
                                   funding_score: float, credit_score: float) -> List[Dict]:
        """Check for special alert conditions."""
        conditions = []

        if rsi <= 25:
            conditions.append({
                "type": "extreme_oversold",
                "severity": "high",
                "message": f"RSI at extreme oversold ({rsi:.1f}). Historical high-reward entry zone for UPST.",
                "action_implication": "Strong buy signal from technicals alone.",
            })
        elif rsi >= 80:
            conditions.append({
                "type": "extreme_overbought",
                "severity": "medium",
                "message": f"RSI overbought ({rsi:.1f}). Near-term pullback risk elevated.",
                "action_implication": "Consider trimming or avoiding new long entries.",
            })

        if bb_pct < 0.05:
            conditions.append({
                "type": "bollinger_band_squeeze_low",
                "severity": "high",
                "message": "Price at or below lower Bollinger Band. Potential mean reversion setup.",
                "action_implication": "Watch for reversal confirmation for entry.",
            })

        if pc_ratio < 0.4:
            conditions.append({
                "type": "extreme_call_buying",
                "severity": "medium",
                "message": f"Put/call ratio very low ({pc_ratio:.2f}). Unusual bullish options positioning.",
                "action_implication": "Institutional bullish conviction signal.",
            })
        elif pc_ratio > 1.8:
            conditions.append({
                "type": "extreme_put_buying",
                "severity": "medium",
                "message": f"Put/call ratio very high ({pc_ratio:.2f}). Heavy hedging or bearish positioning.",
                "action_implication": "Contrarian: could be a sentiment extreme.",
            })

        if funding_score >= 80:
            conditions.append({
                "type": "funding_strength_exceptional",
                "severity": "low",
                "message": "Funding environment is exceptionally strong. Multiple committed partners, long runway.",
                "action_implication": "Reduces existential risk discount. Supports higher valuation multiple.",
            })
        elif funding_score <= 25:
            conditions.append({
                "type": "funding_stress_warning",
                "severity": "high",
                "message": "Funding environment showing stress signals. Concentration or expiry risk elevated.",
                "action_implication": "Risk of funding cliff could impair origination. Reduce position.",
            })

        if credit_score <= 30:
            conditions.append({
                "type": "credit_environment_severe",
                "severity": "high",
                "message": "Credit stress at severe level. HY spreads wide and delinquency elevated.",
                "action_implication": "Likely to impair UPST loan performance. Reduce or avoid.",
            })

        return conditions

    def _summarize(self, action: str, conviction: str, score: float) -> str:
        action_labels = {
            "strong_buy": "STRONG BUY",
            "buy": "BUY",
            "buy_on_pullback": "BUY ON PULLBACK",
            "hold": "HOLD",
            "hold_reduce_risk": "HOLD / REDUCE RISK",
            "reduce": "REDUCE",
            "sell": "SELL",
            "avoid": "AVOID",
        }
        label = action_labels.get(action, action.upper().replace("_", " "))
        return f"{label} | Conviction: {conviction.upper()} | Score: {score:.0f}/100"

    # ─── Probability Engine ───────────────────────────────────────────────────

    def generate_probability_forecasts(self, intelligence_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate bull/base/bear probability scenarios for multiple timeframes.

        Methodology:
        1. Derive base probabilities from composite score
        2. Adjust for time-frame specific factors
        3. Use IV data for near-term expected move calibration
        4. Build price targets for each scenario
        """
        scores = intelligence_data.get("scores", {})
        composite = intelligence_data.get("composite", {}).get("score", 50)
        current_price = intelligence_data.get("technical", {}).get("current_price", 0)
        iv_metrics = intelligence_data.get("options", {}).get("iv_metrics", {})
        avg_iv = (iv_metrics.get("avg_iv", 100) or 100) / 100

        if not current_price:
            return {}

        # Base probabilities from composite score
        bull_base = max(10, min(80, composite * 0.7 + 5))
        bear_base = max(10, min(80, (100 - composite) * 0.6 + 5))
        neutral_base = max(5, 100 - bull_base - bear_base)

        # Normalize
        total = bull_base + bear_base + neutral_base
        bull_p = bull_base / total * 100
        bear_p = bear_base / total * 100
        base_p = neutral_base / total * 100

        timeframes = {
            "1d": {
                "days": 1,
                "vol_scale": 1,
                "bull_adj": 0,
                "bull_move": 0.03,
                "base_move": 0.01,
                "bear_move": -0.04,
            },
            "1w": {
                "days": 5,
                "vol_scale": np.sqrt(5),
                "bull_adj": 2,
                "bull_move": 0.08,
                "base_move": 0.02,
                "bear_move": -0.08,
            },
            "1m": {
                "days": 21,
                "vol_scale": np.sqrt(21),
                "bull_adj": 3,
                "bull_move": 0.20,
                "base_move": 0.05,
                "bear_move": -0.15,
            },
            "3m": {
                "days": 63,
                "vol_scale": np.sqrt(63),
                "bull_adj": 5,
                "bull_move": 0.40,
                "base_move": 0.10,
                "bear_move": -0.25,
            },
            "6m": {
                "days": 126,
                "vol_scale": np.sqrt(126),
                "bull_adj": 7,
                "bull_move": 0.70,
                "base_move": 0.15,
                "bear_move": -0.35,
            },
            "12m": {
                "days": 252,
                "vol_scale": np.sqrt(252),
                "bull_adj": 10,
                "bull_move": 1.20,
                "base_move": 0.25,
                "bear_move": -0.50,
            },
        }

        forecasts = {}
        for tf, params in timeframes.items():
            # Adjust probabilities for time horizon
            adj_bull = min(75, bull_p + params["bull_adj"])
            adj_bear = max(5, bear_p - params["bull_adj"] * 0.5)
            adj_base = max(5, 100 - adj_bull - adj_bear)

            # Normalize
            total_adj = adj_bull + adj_bear + adj_base
            adj_bull /= total_adj / 100
            adj_bear /= total_adj / 100
            adj_base /= total_adj / 100

            # IV-calibrated expected move
            iv_em = avg_iv * np.sqrt(params["days"] / 252)

            forecasts[tf] = {
                "bull_probability": round(adj_bull, 1),
                "base_probability": round(adj_base, 1),
                "bear_probability": round(adj_bear, 1),
                "bull_price": round(current_price * (1 + params["bull_move"]), 2),
                "base_price": round(current_price * (1 + params["base_move"]), 2),
                "bear_price": round(current_price * (1 + params["bear_move"]), 2),
                "iv_implied_em": round(iv_em * current_price, 2),
                "iv_implied_em_pct": round(iv_em * 100, 1),
                "bull_scenario": self._scenario_text("bull", tf, scores),
                "base_scenario": self._scenario_text("base", tf, scores),
                "bear_scenario": self._scenario_text("bear", tf, scores),
            }

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "current_price": current_price,
            "composite_score": composite,
            "forecasts": forecasts,
            "key_catalysts": self._key_catalysts(scores),
            "key_risks": self._key_risks(scores),
        }

    def _scenario_text(self, scenario: str, timeframe: str, scores: Dict) -> str:
        funding = scores.get("funding_strength", 50)
        origination = scores.get("origination_momentum", 50)
        macro = scores.get("macro_pressure", 50)

        if scenario == "bull":
            return (f"Funding partners expand capacity, origination accelerates, "
                   f"Fed cuts rates, credit conditions normalize. "
                   f"UPST's AI model regains lender confidence.")
        elif scenario == "bear":
            return (f"Funding partners withdraw or reduce commitments, origination stalls, "
                   f"rates stay elevated or rise, credit stress increases. "
                   f"Model performance questioned amid rising defaults.")
        else:
            return (f"Funding stable at current levels, origination grows modestly, "
                   f"macro relatively unchanged. Business executes but re-rating "
                   f"limited by rate environment.")

    def _key_catalysts(self, scores: Dict) -> List[str]:
        catalysts = []
        if scores.get("funding_strength", 50) < 60:
            catalysts.append("New forward flow or funding partnership announcement")
        if scores.get("origination_momentum", 50) < 60:
            catalysts.append("Origination volume beat or acceleration signal")
        if scores.get("macro_pressure", 50) < 60:
            catalysts.append("Fed rate cut or dovish pivot")
        catalysts.append("Quarterly earnings beat + guidance raise")
        catalysts.append("ABS/securitization market reopening at tighter spreads")
        catalysts.append("Large new bank partner or institutional funding commitment")
        return catalysts

    def _key_risks(self, scores: Dict) -> List[str]:
        risks = []
        risks.append("Funding partner withdrawal or facility expiration")
        risks.append("Origination volume miss or guidance cut")
        if scores.get("credit_stress", 50) < 60:
            risks.append("Rising delinquency on UPST-originated loans")
        risks.append("Interest rates remain elevated longer than expected")
        risks.append("AI model underperformance vs traditional credit models")
        risks.append("Regulatory scrutiny of AI-based lending")
        return risks
