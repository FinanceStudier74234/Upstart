"""
UPST Intelligence Platform - Scoring Engine
Computes all 8 intelligence scores with transparent formulas and weightings.
"""
import numpy as np
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ScoringEngine:
    """
    Produces 8 core intelligence scores (0-100) for UPST:
    1. Funding Strength Score
    2. Origination Momentum Score
    3. Macro Pressure Score
    4. Credit Stress Score
    5. Valuation Attractiveness Score
    6. Options Sentiment Score
    7. Technical Strength Score
    8. Composite Opportunity Score
    """

    # Configurable weights for composite score
    DEFAULT_WEIGHTS = {
        "funding_strength": 0.20,
        "origination_momentum": 0.15,
        "macro_pressure": 0.12,
        "credit_stress": 0.10,
        "valuation_attractiveness": 0.15,
        "options_sentiment": 0.12,
        "technical_strength": 0.16,
    }

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights = weights or self.DEFAULT_WEIGHTS

    # ─── 1. Funding Strength Score ───────────────────────────────────────────

    def compute_funding_strength(self, funding_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Funding Strength Score Formula:
        - Total committed funding: 25 pts
        - Months of origination coverage: 20 pts
        - Funding diversification: 20 pts
        - Near-term expiry risk: 20 pts
        - Forward flow vs warehouse mix: 15 pts
        Total: 100 pts
        """
        components = {}

        total_committed = funding_data.get("total_committed_funding_m", 0) or 0
        months_coverage = funding_data.get("months_of_coverage", 0) or 0
        diversity_score = funding_data.get("diversification_score", 50) or 50
        expiring_pct = funding_data.get("expiring_90d_pct", 50) or 50
        forward_flow_pct = funding_data.get("forward_flow_pct", 50) or 50
        active_partners = funding_data.get("active_partner_count", 3) or 3

        # Component 1: Total committed (25 pts)
        # UPST targets: <$1B = weak, $1-3B = moderate, $3-5B = strong, >$5B = very strong
        if total_committed >= 5000: fund_score = 25
        elif total_committed >= 3000: fund_score = 20
        elif total_committed >= 2000: fund_score = 15
        elif total_committed >= 1000: fund_score = 10
        elif total_committed >= 500: fund_score = 5
        else: fund_score = 0
        components["total_committed"] = {"score": fund_score, "max": 25, "value": total_committed}

        # Component 2: Months of coverage (20 pts)
        # 12+ months = max, 6 months = moderate, <3 months = critical
        if months_coverage >= 18: cov_score = 20
        elif months_coverage >= 12: cov_score = 16
        elif months_coverage >= 9: cov_score = 12
        elif months_coverage >= 6: cov_score = 8
        elif months_coverage >= 3: cov_score = 4
        else: cov_score = 0
        components["months_coverage"] = {"score": cov_score, "max": 20, "value": months_coverage}

        # Component 3: Diversification (20 pts)
        # Number of partners + type mix
        if active_partners >= 8: div_score = 20
        elif active_partners >= 6: div_score = 16
        elif active_partners >= 4: div_score = 12
        elif active_partners >= 3: div_score = 8
        elif active_partners >= 2: div_score = 5
        else: div_score = 0
        components["diversification"] = {"score": div_score, "max": 20, "value": active_partners}

        # Component 4: Near-term expiry risk (20 pts)
        # Higher expiring % = lower score
        if expiring_pct <= 5: exp_score = 20
        elif expiring_pct <= 10: exp_score = 16
        elif expiring_pct <= 20: exp_score = 12
        elif expiring_pct <= 30: exp_score = 8
        elif expiring_pct <= 50: exp_score = 4
        else: exp_score = 0
        components["expiry_risk"] = {"score": exp_score, "max": 20, "value": expiring_pct}

        # Component 5: Forward flow quality (15 pts)
        # Higher committed forward flow % = better quality
        if forward_flow_pct >= 70: ff_score = 15
        elif forward_flow_pct >= 50: ff_score = 12
        elif forward_flow_pct >= 30: ff_score = 8
        else: ff_score = 5
        components["forward_flow_quality"] = {"score": ff_score, "max": 15, "value": forward_flow_pct}

        total_score = sum(c["score"] for c in components.values())

        return {
            "score": round(total_score, 1),
            "grade": self._grade(total_score),
            "components": components,
            "interpretation": self._interpret_funding(total_score),
        }

    def _interpret_funding(self, score: float) -> str:
        if score >= 80: return "Funding environment is very strong. Multiple committed partners, long coverage runway."
        elif score >= 65: return "Funding environment is healthy. Good diversification and coverage."
        elif score >= 50: return "Funding is adequate but watch for concentration or upcoming expirations."
        elif score >= 35: return "Funding concerns present. Limited coverage or concentration risk elevated."
        else: return "Funding environment is stressed. High concentration, short runway, or few partners."

    # ─── 2. Origination Momentum Score ───────────────────────────────────────

    def compute_origination_momentum(self, origination_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Origination Momentum Score Formula:
        - YoY growth rate: 30 pts
        - QoQ trend direction: 25 pts
        - Sequential acceleration: 25 pts
        - Absolute volume level: 20 pts
        Total: 100 pts
        """
        components = {}

        yoy_growth = origination_data.get("yoy_growth_pct", 0) or 0
        qoq_growth = origination_data.get("qoq_growth_pct", 0) or 0
        is_accelerating = origination_data.get("is_accelerating", False)
        total_volume_m = origination_data.get("latest_quarter_volume_m", 0) or 0
        growth_trend = origination_data.get("growth_trend", "flat")

        # Component 1: YoY growth (30 pts)
        if yoy_growth >= 50: yoy_score = 30
        elif yoy_growth >= 30: yoy_score = 24
        elif yoy_growth >= 20: yoy_score = 18
        elif yoy_growth >= 10: yoy_score = 12
        elif yoy_growth >= 0: yoy_score = 6
        elif yoy_growth >= -10: yoy_score = 3
        else: yoy_score = 0
        components["yoy_growth"] = {"score": yoy_score, "max": 30, "value": yoy_growth}

        # Component 2: QoQ trend (25 pts)
        if qoq_growth >= 20: qoq_score = 25
        elif qoq_growth >= 10: qoq_score = 20
        elif qoq_growth >= 5: qoq_score = 15
        elif qoq_growth >= 0: qoq_score = 10
        elif qoq_growth >= -10: qoq_score = 5
        else: qoq_score = 0
        components["qoq_trend"] = {"score": qoq_score, "max": 25, "value": qoq_growth}

        # Component 3: Acceleration (25 pts)
        accel_score = 20 if is_accelerating else (10 if growth_trend == "flat" else 3)
        components["acceleration"] = {"score": accel_score, "max": 25, "value": is_accelerating}

        # Component 4: Absolute volume (20 pts)
        # Peak for UPST was ~$4B/quarter; current baseline ~$1-2B
        if total_volume_m >= 3000: vol_score = 20
        elif total_volume_m >= 2000: vol_score = 15
        elif total_volume_m >= 1500: vol_score = 12
        elif total_volume_m >= 1000: vol_score = 8
        elif total_volume_m >= 500: vol_score = 5
        else: vol_score = 2
        components["volume_level"] = {"score": vol_score, "max": 20, "value": total_volume_m}

        total_score = sum(c["score"] for c in components.values())

        return {
            "score": round(total_score, 1),
            "grade": self._grade(total_score),
            "components": components,
            "interpretation": self._interpret_origination(total_score),
        }

    def _interpret_origination(self, score: float) -> str:
        if score >= 80: return "Origination momentum is very strong. Accelerating growth, high volumes."
        elif score >= 65: return "Origination is solid with positive trajectory."
        elif score >= 50: return "Origination growing but modestly. Watch for deceleration."
        elif score >= 35: return "Origination momentum is weak or declining."
        else: return "Origination contraction underway. Business volume significantly impaired."

    # ─── 3. Macro Pressure Score ─────────────────────────────────────────────

    def compute_macro_pressure(self, macro_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Macro Pressure Score Formula (HIGHER = BETTER for UPST):
        - Interest rate environment: 35 pts
        - Consumer health: 25 pts
        - Yield curve shape: 20 pts
        - Financial stress index: 20 pts
        Total: 100 pts
        Note: This score INCREASES as macro improves for UPST
        """
        components = {}
        indicators = macro_data.get("indicators", {})
        derived = macro_data.get("derived", {})

        fed_funds = indicators.get("FEDFUNDS", {}).get("value", 5.0) or 5.0
        unrate = indicators.get("UNRATE", {}).get("value", 4.0) or 4.0
        yield_curve = derived.get("yield_curve_slope", 0.2) or 0.2
        fsi = indicators.get("STLFSI4", {}).get("value", 0) or 0
        rate_env = derived.get("rate_environment", "elevated_rates")

        # Component 1: Rate environment (35 pts)
        # Lower rates = better for UPST's model and investor appetite for ABS
        rate_score_map = {
            "low_rates": 35,
            "moderate_rates": 25,
            "elevated_rates": 12,
            "very_high_rates": 3,
        }
        rate_score = rate_score_map.get(rate_env, 15)
        # Bonus if rates are trending down
        components["rate_environment"] = {"score": rate_score, "max": 35, "value": fed_funds}

        # Component 2: Consumer health (25 pts)
        # Lower unemployment = more creditworthy borrowers
        consumer_health = derived.get("consumer_health", "moderate")
        consumer_map = {"strong": 25, "moderate": 18, "weakening": 10, "weak": 3, "unknown": 15}
        consumer_score = consumer_map.get(consumer_health, 15)
        components["consumer_health"] = {"score": consumer_score, "max": 25, "value": unrate}

        # Component 3: Yield curve (20 pts)
        # Steeper = better for lending spreads; inverted = recessionary
        if yield_curve > 1.0: yc_score = 20
        elif yield_curve > 0.5: yc_score = 16
        elif yield_curve > 0: yc_score = 12
        elif yield_curve > -0.5: yc_score = 7
        else: yc_score = 2
        components["yield_curve"] = {"score": yc_score, "max": 20, "value": yield_curve}

        # Component 4: Financial stress index (20 pts)
        # Lower FSI = better (less stress in financial system)
        if fsi < -0.5: fsi_score = 20
        elif fsi < 0: fsi_score = 16
        elif fsi < 0.5: fsi_score = 12
        elif fsi < 1.0: fsi_score = 7
        else: fsi_score = 2
        components["financial_stress"] = {"score": fsi_score, "max": 20, "value": fsi}

        total_score = sum(c["score"] for c in components.values())

        return {
            "score": round(total_score, 1),
            "grade": self._grade(total_score),
            "components": components,
            "interpretation": self._interpret_macro(total_score),
        }

    def _interpret_macro(self, score: float) -> str:
        if score >= 80: return "Macro environment is highly favorable. Rate cuts, strong consumer, low stress."
        elif score >= 65: return "Macro conditions are supportive for UPST's model."
        elif score >= 50: return "Macro environment is mixed. Monitor rates and credit conditions."
        elif score >= 35: return "Macro headwinds present. Elevated rates or consumer stress limiting UPST."
        else: return "Severe macro headwinds. High rates, financial stress, or recession risk are major threats."

    # ─── 4. Credit Stress Score ───────────────────────────────────────────────

    def compute_credit_stress(self, macro_data: Dict[str, Any], origination_data: Dict = None) -> Dict[str, Any]:
        """
        Credit Stress Score Formula (HIGHER = LESS STRESS = BETTER for UPST):
        - HY Spread level: 30 pts
        - Consumer delinquency rate: 30 pts
        - Credit stress classification: 25 pts
        - Market implied stress: 15 pts
        Total: 100 pts
        """
        components = {}
        indicators = macro_data.get("indicators", {})
        derived = macro_data.get("derived", {})

        hy_spread = indicators.get("BAMLH0A0HYM2", {}).get("value", 350) or 350
        delinquency = indicators.get("DPSACBW027SBOG", {}).get("value", 2.5) or 2.5
        credit_stress = derived.get("credit_stress_level", "moderate")

        # Component 1: HY Spread (30 pts) - Lower spread = less stress
        if hy_spread < 250: hy_score = 30
        elif hy_spread < 300: hy_score = 25
        elif hy_spread < 400: hy_score = 18
        elif hy_spread < 500: hy_score = 10
        elif hy_spread < 700: hy_score = 4
        else: hy_score = 0
        components["hy_spread"] = {"score": hy_score, "max": 30, "value": hy_spread}

        # Component 2: Delinquency rate (30 pts) - Lower = better
        if delinquency < 1.5: del_score = 30
        elif delinquency < 2.0: del_score = 24
        elif delinquency < 2.5: del_score = 18
        elif delinquency < 3.0: del_score = 12
        elif delinquency < 4.0: del_score = 6
        else: del_score = 0
        components["delinquency"] = {"score": del_score, "max": 30, "value": delinquency}

        # Component 3: Overall credit stress (25 pts)
        stress_map = {"low": 25, "moderate": 18, "elevated": 10, "severe": 2, "unknown": 15}
        stress_score = stress_map.get(credit_stress, 15)
        components["credit_stress_level"] = {"score": stress_score, "max": 25, "value": credit_stress}

        # Component 4: Market-implied (15 pts) - Use VIX proxy or FSI
        fsi = indicators.get("STLFSI4", {}).get("value", 0) or 0
        if fsi < -0.5: mkt_score = 15
        elif fsi < 0: mkt_score = 12
        elif fsi < 0.5: mkt_score = 8
        else: mkt_score = 3
        components["market_stress"] = {"score": mkt_score, "max": 15, "value": fsi}

        total_score = sum(c["score"] for c in components.values())

        return {
            "score": round(total_score, 1),
            "grade": self._grade(total_score),
            "components": components,
            "interpretation": self._interpret_credit(total_score),
        }

    def _interpret_credit(self, score: float) -> str:
        if score >= 80: return "Credit environment is benign. Low spreads, low delinquency, minimal stress."
        elif score >= 65: return "Credit conditions are healthy and supportive for marketplace lending."
        elif score >= 50: return "Credit conditions are manageable but warrant monitoring."
        elif score >= 35: return "Credit stress is elevated. HY spreads wide or delinquency rising."
        else: return "Severe credit stress. Significant risk to UPST loan performance and funding costs."

    # ─── 5. Valuation Attractiveness Score ───────────────────────────────────

    def compute_valuation_attractiveness(self, fundamentals: Dict[str, Any]) -> Dict[str, Any]:
        """
        Valuation Attractiveness Score Formula:
        - EV/Revenue vs historical: 30 pts
        - Price/Sales ratio: 25 pts
        - Revenue growth context: 25 pts
        - vs Peer multiples: 20 pts
        Total: 100 pts
        """
        components = {}

        ps_ratio = fundamentals.get("ps_ratio", 5.0) or 5.0
        ev_revenue = fundamentals.get("ev_revenue", 5.0) or 5.0
        revenue_growth = (fundamentals.get("revenue_growth", 0) or 0) * 100
        analyst_target = fundamentals.get("analyst_target", 0) or 0
        current_price = fundamentals.get("price", 0) or 0

        # Component 1: EV/Revenue (30 pts)
        # UPST traded at 20-50x at peak; current target: 3-8x = reasonable for hypergrowth fintech
        if ev_revenue < 2: ev_score = 30      # Very cheap
        elif ev_revenue < 3: ev_score = 27
        elif ev_revenue < 5: ev_score = 22
        elif ev_revenue < 8: ev_score = 15
        elif ev_revenue < 12: ev_score = 8
        elif ev_revenue < 20: ev_score = 3
        else: ev_score = 0  # Very expensive
        components["ev_revenue"] = {"score": ev_score, "max": 30, "value": ev_revenue}

        # Component 2: P/S ratio (25 pts)
        if ps_ratio < 2: ps_score = 25
        elif ps_ratio < 3: ps_score = 22
        elif ps_ratio < 5: ps_score = 17
        elif ps_ratio < 8: ps_score = 11
        elif ps_ratio < 15: ps_score = 5
        else: ps_score = 0
        components["price_sales"] = {"score": ps_score, "max": 25, "value": ps_ratio}

        # Component 3: Revenue growth (25 pts)
        # Higher growth justifies higher multiple
        if revenue_growth >= 50: growth_score = 25
        elif revenue_growth >= 30: growth_score = 20
        elif revenue_growth >= 20: growth_score = 15
        elif revenue_growth >= 10: growth_score = 10
        elif revenue_growth >= 0: growth_score = 5
        else: growth_score = 0
        components["revenue_growth"] = {"score": growth_score, "max": 25, "value": revenue_growth}

        # Component 4: Analyst target upside (20 pts)
        if analyst_target > 0 and current_price > 0:
            upside_pct = (analyst_target - current_price) / current_price * 100
            if upside_pct >= 50: analyst_score = 20
            elif upside_pct >= 30: analyst_score = 16
            elif upside_pct >= 15: analyst_score = 12
            elif upside_pct >= 0: analyst_score = 7
            else: analyst_score = 2
        else:
            analyst_score = 10  # Neutral if no data
        components["analyst_target"] = {"score": analyst_score, "max": 20, "value": analyst_target}

        total_score = sum(c["score"] for c in components.values())

        return {
            "score": round(total_score, 1),
            "grade": self._grade(total_score),
            "components": components,
            "interpretation": self._interpret_valuation(total_score),
        }

    def _interpret_valuation(self, score: float) -> str:
        if score >= 80: return "Valuation is very attractive relative to growth and peers. Strong buy case."
        elif score >= 65: return "Valuation is reasonable with upside potential."
        elif score >= 50: return "Valuation is fair. Priced for moderate expectations."
        elif score >= 35: return "Valuation appears stretched for current fundamentals."
        else: return "Valuation is expensive. Risk/reward unfavorable at current multiples."

    # ─── 6. Options Sentiment Score (passed from options engine) ─────────────

    # ─── 7. Technical Strength Score (passed from technical engine) ───────────

    # ─── 8. Composite Score ───────────────────────────────────────────────────

    def compute_composite_score(self, scores: Dict[str, float], weights: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Composite Opportunity Score = Weighted average of all sub-scores.

        Formula:
        Composite = Σ (score_i × weight_i) / Σ weights_i

        Default weights:
        - Funding Strength: 20%
        - Origination Momentum: 15%
        - Macro Pressure: 12%
        - Credit Stress: 10%
        - Valuation Attractiveness: 15%
        - Options Sentiment: 12%
        - Technical Strength: 16%
        """
        weights = weights or self.weights

        weighted_sum = 0
        total_weight = 0
        contributions = {}

        for key, weight in weights.items():
            score_val = scores.get(key, 50)
            contribution = score_val * weight
            weighted_sum += contribution
            total_weight += weight
            contributions[key] = {
                "score": score_val,
                "weight": weight,
                "contribution": round(contribution, 2),
            }

        composite = weighted_sum / total_weight if total_weight > 0 else 50

        return {
            "score": round(composite, 1),
            "grade": self._grade(composite),
            "contributions": contributions,
            "recommendation": self._score_to_recommendation(composite, scores),
            "confidence": self._compute_confidence(scores),
            "interpretation": self._interpret_composite(composite),
        }

    def _score_to_recommendation(self, composite: float, scores: Dict[str, float]) -> str:
        """Map composite score to trading recommendation."""
        tech = scores.get("technical_strength", 50)
        valuation = scores.get("valuation_attractiveness", 50)
        options = scores.get("options_sentiment", 50)
        macro = scores.get("macro_pressure", 50)
        funding = scores.get("funding_strength", 50)

        # High conviction cases
        if composite >= 75 and tech >= 60 and valuation >= 60:
            return "strong_buy"
        elif composite >= 65 and (tech >= 55 or valuation >= 65):
            return "buy"
        elif composite >= 60:
            return "buy_on_pullback"
        elif composite >= 50:
            return "hold"
        elif composite >= 40:
            return "hold_reduce_risk"
        elif composite >= 35:
            return "reduce"
        elif composite >= 25:
            return "sell"
        else:
            return "avoid"

    def _compute_confidence(self, scores: Dict[str, float]) -> str:
        """Compute recommendation confidence based on signal alignment."""
        values = list(scores.values())
        if not values:
            return "low"
        std_dev = np.std(values)
        if std_dev < 10:
            return "high"  # All signals aligned
        elif std_dev < 20:
            return "medium"
        else:
            return "low"  # Conflicting signals

    def _interpret_composite(self, score: float) -> str:
        if score >= 80: return "All systems go. UPST shows exceptional opportunity across most dimensions."
        elif score >= 70: return "Strong opportunity signal. Multiple positive factors converging."
        elif score >= 60: return "Above-average setup. Favorable bias with some mixed signals."
        elif score >= 50: return "Neutral to slightly positive. No strong directional edge."
        elif score >= 40: return "Below average setup. Notable headwinds in multiple dimensions."
        elif score >= 30: return "Avoid or reduce. Multiple risk factors present."
        else: return "High-risk environment. Significant deterioration across key metrics."

    def _grade(self, score: float) -> str:
        if score >= 90: return "A+"
        elif score >= 80: return "A"
        elif score >= 70: return "B+"
        elif score >= 60: return "B"
        elif score >= 50: return "C+"
        elif score >= 40: return "C"
        elif score >= 30: return "D"
        else: return "F"

    def compute_all_scores(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Compute all 8 scores from a unified data bundle."""
        funding = self.compute_funding_strength(data.get("funding", {}))
        origination = self.compute_origination_momentum(data.get("origination", {}))
        macro = self.compute_macro_pressure(data.get("macro", {}))
        credit = self.compute_credit_stress(data.get("macro", {}))
        valuation = self.compute_valuation_attractiveness(data.get("fundamentals", {}))

        # Options and technical scores come pre-computed
        options_score = data.get("options_score", 50)
        technical_score = data.get("technical_score", 50)

        scores = {
            "funding_strength": funding["score"],
            "origination_momentum": origination["score"],
            "macro_pressure": macro["score"],
            "credit_stress": credit["score"],
            "valuation_attractiveness": valuation["score"],
            "options_sentiment": options_score,
            "technical_strength": technical_score,
        }

        composite = self.compute_composite_score(scores)

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "scores": scores,
            "details": {
                "funding_strength": funding,
                "origination_momentum": origination,
                "macro_pressure": macro,
                "credit_stress": credit,
                "valuation_attractiveness": valuation,
                "options_sentiment": {"score": options_score},
                "technical_strength": {"score": technical_score},
            },
            "composite": composite,
            "weights": self.weights,
        }
