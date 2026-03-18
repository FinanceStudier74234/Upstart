"""
UPST Intelligence Platform - Valuation Engine
Multi-scenario valuation: EV/Revenue, DCF proxies, peer comparison, bull/base/bear targets.
"""
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


# Known UPST peer comparable multiples (approximate, update periodically)
PEER_MULTIPLES = {
    "AFRM": {"ps_ratio": 4.5, "ev_revenue": 3.8, "growth_rate": 0.40, "name": "Affirm"},
    "SOFI": {"ps_ratio": 2.5, "ev_revenue": 2.2, "growth_rate": 0.25, "name": "SoFi Technologies"},
    "LC": {"ps_ratio": 1.2, "ev_revenue": 1.0, "growth_rate": 0.10, "name": "LendingClub"},
    "ENOVA": {"ps_ratio": 0.8, "ev_revenue": 0.7, "growth_rate": 0.12, "name": "Enova International"},
    "HOOD": {"ps_ratio": 5.0, "ev_revenue": 4.5, "growth_rate": 0.35, "name": "Robinhood"},
    "NU": {"ps_ratio": 7.0, "ev_revenue": 6.5, "growth_rate": 0.50, "name": "Nu Holdings"},
}

# UPST historical revenue (quarterly, $M) - updated to latest known
UPST_REVENUE_HISTORY = [
    {"period": "Q1-2022", "revenue": 310.1, "adj_ebitda": 68.7},
    {"period": "Q2-2022", "revenue": 228.2, "adj_ebitda": 35.4},
    {"period": "Q3-2022", "revenue": 164.8, "adj_ebitda": -31.8},
    {"period": "Q4-2022", "revenue": 147.4, "adj_ebitda": -53.4},
    {"period": "Q1-2023", "revenue": 102.7, "adj_ebitda": -40.5},
    {"period": "Q2-2023", "revenue": 135.8, "adj_ebitda": -32.4},
    {"period": "Q3-2023", "revenue": 134.5, "adj_ebitda": -33.3},
    {"period": "Q4-2023", "revenue": 140.3, "adj_ebitda": -26.0},
    {"period": "Q1-2024", "revenue": 127.8, "adj_ebitda": -31.0},
    {"period": "Q2-2024", "revenue": 150.4, "adj_ebitda": -24.5},
    {"period": "Q3-2024", "revenue": 162.1, "adj_ebitda": -14.3},
    {"period": "Q4-2024", "revenue": 184.4, "adj_ebitda": 3.2},
]

# UPST origination history (quarterly, $M)
UPST_ORIGINATION_HISTORY = [
    {"period": "Q1-2022", "volume_m": 4508, "loan_count": 205580},
    {"period": "Q2-2022", "volume_m": 3484, "loan_count": 150889},
    {"period": "Q3-2022", "volume_m": 1702, "loan_count": 72966},
    {"period": "Q4-2022", "volume_m": 1033, "loan_count": 45166},
    {"period": "Q1-2023", "volume_m": 982, "loan_count": 42614},
    {"period": "Q2-2023", "volume_m": 1098, "loan_count": 48522},
    {"period": "Q3-2023", "volume_m": 1184, "loan_count": 54779},
    {"period": "Q4-2023", "volume_m": 1249, "loan_count": 58156},
    {"period": "Q1-2024", "volume_m": 1113, "loan_count": 50752},
    {"period": "Q2-2024", "volume_m": 1584, "loan_count": 71616},
    {"period": "Q3-2024", "volume_m": 1580, "loan_count": 72875},
    {"period": "Q4-2024", "volume_m": 1770, "loan_count": 77483},
]


class ValuationEngine:
    """
    UPST-specific valuation analysis with multi-scenario models.
    """

    def __init__(self):
        self.revenue_history = UPST_REVENUE_HISTORY
        self.origination_history = UPST_ORIGINATION_HISTORY

    def get_origination_data(self) -> Dict[str, Any]:
        """Return origination metrics and trends."""
        history = self.origination_history
        if not history:
            return {}

        latest = history[-1]
        prev_quarter = history[-2] if len(history) >= 2 else latest
        year_ago = history[-5] if len(history) >= 5 else history[0]

        qoq_growth = (latest["volume_m"] - prev_quarter["volume_m"]) / prev_quarter["volume_m"] * 100
        yoy_growth = (latest["volume_m"] - year_ago["volume_m"]) / year_ago["volume_m"] * 100

        # Trailing 4Q total
        ttm_volume = sum(h["volume_m"] for h in history[-4:])
        avg_loan_size = latest["volume_m"] * 1e6 / max(latest["loan_count"], 1)

        # Trend: are last 4 quarters growing?
        recent = [h["volume_m"] for h in history[-4:]]
        is_accelerating = all(recent[i] <= recent[i+1] for i in range(len(recent)-1))

        # Growth trend
        if qoq_growth >= 10 and yoy_growth >= 20:
            growth_trend = "strong_growth"
        elif qoq_growth >= 5 or yoy_growth >= 10:
            growth_trend = "moderate_growth"
        elif qoq_growth >= 0:
            growth_trend = "stable"
        else:
            growth_trend = "declining"

        return {
            "latest_quarter": latest["period"],
            "latest_quarter_volume_m": latest["volume_m"],
            "latest_loan_count": latest["loan_count"],
            "avg_loan_size": round(avg_loan_size, 0),
            "prev_quarter_volume_m": prev_quarter["volume_m"],
            "year_ago_volume_m": year_ago["volume_m"],
            "qoq_growth_pct": round(qoq_growth, 1),
            "yoy_growth_pct": round(yoy_growth, 1),
            "ttm_volume_m": round(ttm_volume, 0),
            "is_accelerating": is_accelerating,
            "growth_trend": growth_trend,
            "history": history,
            "projected_next_quarter": self._project_next_quarter(history),
        }

    def _project_next_quarter(self, history: List[Dict]) -> Dict[str, Any]:
        """Project next quarter origination using recent trend."""
        if len(history) < 4:
            return {}

        recent = [h["volume_m"] for h in history[-4:]]
        avg_growth = sum(
            (recent[i+1] - recent[i]) / recent[i] for i in range(len(recent)-1)
        ) / (len(recent) - 1)

        bull = recent[-1] * (1 + max(avg_growth * 2, 0.15))
        base = recent[-1] * (1 + max(avg_growth, 0.05))
        bear = recent[-1] * (1 + min(avg_growth, -0.05))

        return {
            "bull_case_m": round(bull, 0),
            "base_case_m": round(base, 0),
            "bear_case_m": round(max(bear, recent[-1] * 0.85), 0),
            "avg_quarterly_growth_pct": round(avg_growth * 100, 1),
        }

    def compute_valuation_scenarios(self, fundamentals: Dict, spot_price: float) -> Dict[str, Any]:
        """
        Multi-scenario valuation matrix:
        - Bull: High growth, margin expansion, multiple re-rating
        - Base: Moderate growth, current margins
        - Bear: Low growth, margin pressure, multiple compression
        """
        if not spot_price:
            return {}

        market_cap = fundamentals.get("market_cap_m", spot_price * 90)  # Rough estimate
        revenue_ttm = fundamentals.get("revenue_ttm_m", 600)
        shares = fundamentals.get("shares_outstanding", 0) or 90e6  # ~90M shares
        ev = fundamentals.get("enterprise_value_m", market_cap)
        cash = fundamentals.get("cash_m", 500)

        current_ps = spot_price / max(revenue_ttm / (shares / 1e6), 0.01)
        current_ev_rev = ev / max(revenue_ttm, 1)

        # Revenue growth scenarios
        scenarios = {
            "bull": {
                "revenue_growth_yr1": 0.45,
                "revenue_growth_yr2": 0.40,
                "revenue_growth_yr3": 0.35,
                "target_ebitda_margin": 0.20,
                "exit_multiple_ev_rev": 8.0,
                "label": "Bull Case",
                "description": "Rate cuts, origination boom, funding expansion",
            },
            "base": {
                "revenue_growth_yr1": 0.25,
                "revenue_growth_yr2": 0.20,
                "revenue_growth_yr3": 0.18,
                "target_ebitda_margin": 0.08,
                "exit_multiple_ev_rev": 5.0,
                "label": "Base Case",
                "description": "Steady recovery, moderate rate decline",
            },
            "bear": {
                "revenue_growth_yr1": 0.05,
                "revenue_growth_yr2": 0.08,
                "revenue_growth_yr3": 0.10,
                "target_ebitda_margin": -0.05,
                "exit_multiple_ev_rev": 2.5,
                "label": "Bear Case",
                "description": "Rates elevated, funding stress, slow growth",
            },
        }

        results = {}
        for scenario_name, params in scenarios.items():
            # Project revenue
            rev_y1 = revenue_ttm * (1 + params["revenue_growth_yr1"])
            rev_y2 = rev_y1 * (1 + params["revenue_growth_yr2"])
            rev_y3 = rev_y2 * (1 + params["revenue_growth_yr3"])

            # Target EV and equity value
            target_ev = rev_y3 * params["exit_multiple_ev_rev"]
            target_equity = target_ev + cash
            target_price_per_share = target_equity / (shares / 1e6)

            upside = (target_price_per_share - spot_price) / spot_price * 100

            results[scenario_name] = {
                "label": params["label"],
                "description": params["description"],
                "revenue_yr1_m": round(rev_y1, 0),
                "revenue_yr2_m": round(rev_y2, 0),
                "revenue_yr3_m": round(rev_y3, 0),
                "target_ev_rev_multiple": params["exit_multiple_ev_rev"],
                "target_ev_m": round(target_ev, 0),
                "target_price": round(target_price_per_share, 2),
                "upside_pct": round(upside, 1),
                "implied_ebitda_margin": params["target_ebitda_margin"],
            }

        # Current metrics
        current = {
            "spot_price": spot_price,
            "revenue_ttm_m": revenue_ttm,
            "market_cap_m": market_cap,
            "ev_m": ev,
            "ev_revenue_multiple": round(current_ev_rev, 2),
            "ps_ratio": round(current_ps, 2),
            "cash_m": cash,
            "shares_m": round(shares / 1e6, 1),
        }

        # Price target matrix
        price_targets = {
            "bear_1y": results["bear"]["target_price"],
            "base_1y": results["base"]["target_price"],
            "bull_1y": results["bull"]["target_price"],
            "avg_analyst_target": fundamentals.get("analyst_target", 0),
        }

        return {
            "current": current,
            "scenarios": results,
            "price_targets": price_targets,
            "revenue_history": self.revenue_history,
            "origination_history": self.origination_history,
            "peer_comparison": self.get_peer_comparison(current_ev_rev, current_ps),
            "timestamp": datetime.utcnow().isoformat(),
        }

    def get_peer_comparison(self, upst_ev_rev: float, upst_ps: float) -> List[Dict]:
        """Compare UPST multiples to peers."""
        peers = []
        for ticker, data in PEER_MULTIPLES.items():
            peers.append({
                "ticker": ticker,
                "name": data["name"],
                "ev_revenue": data["ev_revenue"],
                "ps_ratio": data["ps_ratio"],
                "growth_rate_pct": data["growth_rate"] * 100,
                "ev_rev_premium_vs_upst": round(data["ev_revenue"] - upst_ev_rev, 2),
            })

        # Add UPST row
        peers.insert(0, {
            "ticker": "UPST",
            "name": "Upstart Holdings",
            "ev_revenue": round(upst_ev_rev, 2),
            "ps_ratio": round(upst_ps, 2),
            "growth_rate_pct": None,  # Will be filled from live data
            "ev_rev_premium_vs_upst": 0,
        })

        return peers

    def compute_origination_required_for_target(self, target_price: float,
                                                  current_price: float,
                                                  current_revenue_ttm_m: float,
                                                  current_ps: float) -> Dict[str, Any]:
        """
        'What would it take for UPST to reach $X price?' Calculator.
        Assumes multiple stays constant, computes required revenue.
        """
        upside = (target_price / current_price - 1) * 100
        required_revenue = current_revenue_ttm_m * (target_price / current_price)
        years_at_20_growth = 0
        rev = current_revenue_ttm_m
        while rev < required_revenue and years_at_20_growth < 10:
            rev *= 1.20
            years_at_20_growth += 1

        years_at_30_growth = 0
        rev = current_revenue_ttm_m
        while rev < required_revenue and years_at_30_growth < 10:
            rev *= 1.30
            years_at_30_growth += 1

        # Origination → Revenue: UPST takes ~5-8% of originations as fee revenue
        # Assume 6% take rate
        take_rate = 0.065
        required_origination_annual = required_revenue / take_rate
        required_origination_quarterly = required_origination_annual / 4

        return {
            "target_price": target_price,
            "current_price": current_price,
            "required_upside_pct": round(upside, 1),
            "required_revenue_ttm_m": round(required_revenue, 0),
            "current_revenue_ttm_m": current_revenue_ttm_m,
            "revenue_multiple_needed": round(required_revenue / current_revenue_ttm_m, 2),
            "years_at_20pct_growth": years_at_20_growth,
            "years_at_30pct_growth": years_at_30_growth,
            "required_quarterly_origination_m": round(required_origination_quarterly, 0),
            "required_annual_origination_m": round(required_origination_annual, 0),
            "assumed_take_rate": take_rate,
        }

    def compute_rates_sensitivity(self, current_price: float,
                                   rate_changes: List[float] = None) -> List[Dict]:
        """
        'Rates down X bps' simulator.
        Estimates impact on UPST valuation from rate changes.
        """
        rate_changes = rate_changes or [-200, -150, -100, -50, 0, 50, 100, 150]

        # UPST is highly rate-sensitive:
        # - Lower rates → lower cost of capital for ABS → higher originations → higher revenue
        # - Each 100bps cut historically = ~25-40% more origination volume (rough estimate)
        # - Multiple expansion also occurs as growth story strengthens
        results = []

        for bp_change in rate_changes:
            # Origination volume impact (rough model)
            origination_impact_pct = -bp_change / 100 * 20  # Each 100bps cut ≈ +20% vol

            # Multiple expansion/compression
            # At peak origination periods, UPST traded at 50-100x+ PS
            # Currently depressed; rate cuts could drive re-rating
            if bp_change <= -150:
                multiple_change_pct = 40
            elif bp_change <= -100:
                multiple_change_pct = 25
            elif bp_change <= -50:
                multiple_change_pct = 12
            elif bp_change == 0:
                multiple_change_pct = 0
            elif bp_change <= 50:
                multiple_change_pct = -10
            elif bp_change <= 100:
                multiple_change_pct = -20
            else:
                multiple_change_pct = -30

            # Combined price impact
            combined_impact = origination_impact_pct + multiple_change_pct
            implied_price = current_price * (1 + combined_impact / 100)

            results.append({
                "rate_change_bps": bp_change,
                "label": f"{'↓' if bp_change < 0 else '↑' if bp_change > 0 else '='} {abs(bp_change)}bps",
                "origination_impact_pct": round(origination_impact_pct, 1),
                "multiple_change_pct": round(multiple_change_pct, 1),
                "combined_price_impact_pct": round(combined_impact, 1),
                "implied_price": round(implied_price, 2),
                "implied_upside_pct": round((implied_price - current_price) / current_price * 100, 1),
            })

        return results
