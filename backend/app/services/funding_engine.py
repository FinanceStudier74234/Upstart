"""
UPST Intelligence Platform - Funding Engine
Analyzes Upstart's funding ecosystem: partners, facilities, coverage, stress metrics.
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import logging

logger = logging.getLogger(__name__)


class FundingEngine:
    """
    UPST-specific funding analysis.
    Tracks all known funding agreements, computes coverage, stress warnings.
    """

    def __init__(self, sec_adapter=None):
        self.sec_adapter = sec_adapter

    def compute_funding_snapshot(self, agreements: List[Dict],
                                  quarterly_origination_m: float = 1500) -> Dict[str, Any]:
        """
        Compute full funding snapshot from list of agreements.

        Args:
            agreements: List of funding agreement dicts
            quarterly_origination_m: Latest quarterly origination volume in $M
        """
        now = datetime.utcnow()
        annualized_origination = quarterly_origination_m * 4

        active = []
        expiring_90d = []
        expiring_180d = []
        expired = []

        for ag in agreements:
            status = ag.get("status", "unknown")
            exp_date_str = ag.get("expiration_date") or ag.get("expiration")

            exp_date = None
            if exp_date_str:
                try:
                    exp_date = datetime.strptime(str(exp_date_str)[:10], "%Y-%m-%d")
                except:
                    pass

            if status in ["active", "announced"]:
                active.append(ag)
                if exp_date:
                    days_to_exp = (exp_date - now).days
                    if days_to_exp < 0:
                        expired.append(ag)
                        active.remove(ag)
                    elif days_to_exp < 90:
                        expiring_90d.append(ag)
                    elif days_to_exp < 180:
                        expiring_180d.append(ag)

        # Compute totals
        total_committed = sum(ag.get("committed_amount", 0) or 0 for ag in active)
        total_available = sum(ag.get("available_amount", 0) or 0 for ag in active)
        expiring_90d_amount = sum(ag.get("committed_amount", 0) or 0 for ag in expiring_90d)

        # Partner count and type breakdown
        partner_types: Dict[str, float] = {}
        for ag in active:
            ag_type = ag.get("agreement_type", "other")
            partner_types[ag_type] = partner_types.get(ag_type, 0) + (ag.get("committed_amount", 0) or 0)

        # Coverage analysis
        months_of_coverage = (total_available / (annualized_origination / 12)) if annualized_origination > 0 else 0
        forward_flow_pct = (partner_types.get("forward_flow", 0) / max(total_committed, 1)) * 100

        # Diversification score (Herfindahl-style)
        if total_committed > 0:
            shares = [(ag.get("committed_amount", 0) or 0) / total_committed for ag in active]
            hhi = sum(s ** 2 for s in shares)
            # 1.0 = monopoly, approaching 0 = perfect diversity
            # Convert to 0-100 diversity score
            diversification_score = max(0, min(100, (1 - hhi) * 100))
        else:
            diversification_score = 0

        # Expiry risk score
        expiry_risk_pct = (expiring_90d_amount / max(total_committed, 1)) * 100

        # Coverage by type
        forward_flow_total = partner_types.get("forward_flow", 0)
        warehouse_total = partner_types.get("warehouse", 0)
        abs_total = partner_types.get("securitization", 0)

        # Warnings
        warnings = []
        if expiry_risk_pct > 30:
            warnings.append({
                "level": "critical",
                "message": f"{expiry_risk_pct:.0f}% of funding expires in 90 days. Renewal risk is significant.",
            })
        elif expiry_risk_pct > 15:
            warnings.append({
                "level": "warning",
                "message": f"{expiry_risk_pct:.0f}% of funding expires in 90 days. Monitor renewal progress.",
            })

        if months_of_coverage < 3:
            warnings.append({
                "level": "critical",
                "message": f"Only {months_of_coverage:.1f} months of funding coverage at current origination pace.",
            })
        elif months_of_coverage < 6:
            warnings.append({
                "level": "warning",
                "message": f"{months_of_coverage:.1f} months of coverage. Funding gap risk if originations grow.",
            })

        if len(active) < 3:
            warnings.append({
                "level": "warning",
                "message": f"Only {len(active)} active funding partners. Concentration risk elevated.",
            })

        # Top 3 partners concentration
        top3_amount = sum(sorted([ag.get("committed_amount", 0) or 0 for ag in active], reverse=True)[:3])
        top3_pct = (top3_amount / max(total_committed, 1)) * 100

        if top3_pct > 80:
            warnings.append({
                "level": "warning",
                "message": f"Top 3 partners = {top3_pct:.0f}% of funding. Concentration risk.",
            })

        return {
            "timestamp": datetime.utcnow().isoformat(),
            # Totals
            "total_committed_funding_m": round(total_committed, 1),
            "total_available_funding_m": round(total_available, 1),
            "active_agreement_count": len(active),
            "active_partner_count": len(set(ag.get("partner_name", "") for ag in active)),
            # Expiry analysis
            "expiring_90d_amount_m": round(expiring_90d_amount, 1),
            "expiring_90d_pct": round(expiry_risk_pct, 1),
            "expiring_90d_agreements": expiring_90d,
            "expiring_180d_agreements": expiring_180d,
            "expired_agreements": expired,
            # Coverage
            "quarterly_origination_m": quarterly_origination_m,
            "annualized_origination_m": round(annualized_origination, 1),
            "months_of_coverage": round(months_of_coverage, 1),
            "coverage_ratio": round(total_available / max(annualized_origination, 1), 2),
            # Type breakdown
            "forward_flow_m": round(forward_flow_total, 1),
            "warehouse_m": round(warehouse_total, 1),
            "abs_m": round(abs_total, 1),
            "forward_flow_pct": round(forward_flow_pct, 1),
            # Diversification
            "diversification_score": round(diversification_score, 1),
            "top3_concentration_pct": round(top3_pct, 1),
            # Agreements list
            "active_agreements": active,
            # Warnings
            "warnings": warnings,
            "has_critical_warning": any(w["level"] == "critical" for w in warnings),
        }

    def compute_funding_stress_indicators(self, snapshot: Dict) -> Dict[str, Any]:
        """Compute specific stress indicators and cliff analysis."""
        warnings = snapshot.get("warnings", [])
        months_coverage = snapshot.get("months_of_coverage", 12)
        expiry_pct = snapshot.get("expiring_90d_pct", 0)
        diversification = snapshot.get("diversification_score", 50)
        partner_count = snapshot.get("active_partner_count", 0)

        # Funding cliff risk: When does UPST run out of funding coverage?
        if months_coverage >= 24:
            cliff_risk = "none"
            cliff_severity = 0
        elif months_coverage >= 18:
            cliff_risk = "distant"
            cliff_severity = 10
        elif months_coverage >= 12:
            cliff_risk = "moderate"
            cliff_severity = 30
        elif months_coverage >= 6:
            cliff_risk = "elevated"
            cliff_severity = 60
        else:
            cliff_risk = "imminent"
            cliff_severity = 90

        # Rollover risk
        rollover_risk = "low" if expiry_pct < 10 else "medium" if expiry_pct < 30 else "high"

        # Concentration risk
        top3 = snapshot.get("top3_concentration_pct", 50)
        concentration_risk = "low" if top3 < 50 else "medium" if top3 < 70 else "high"

        return {
            "cliff_risk_level": cliff_risk,
            "cliff_severity_score": cliff_severity,
            "rollover_risk": rollover_risk,
            "concentration_risk": concentration_risk,
            "key_stress_indicators": {
                "funding_cliff_risk": cliff_severity > 50,
                "near_term_expiry_risk": expiry_pct > 20,
                "partner_concentration": top3 > 70,
                "low_partner_count": partner_count < 4,
            },
            "stress_summary": self._stress_summary(cliff_severity, expiry_pct, concentration_risk),
        }

    def _stress_summary(self, cliff_severity: int, expiry_pct: float, concentration: str) -> str:
        if cliff_severity > 70 or expiry_pct > 40:
            return "CRITICAL: Funding stress indicators at dangerous levels. Immediate attention required."
        elif cliff_severity > 40 or expiry_pct > 20 or concentration == "high":
            return "ELEVATED: Multiple funding stress factors present. Monitor closely."
        elif cliff_severity > 20 or expiry_pct > 10:
            return "MODERATE: Some funding pressure present but manageable with proactive management."
        else:
            return "LOW: Funding environment is healthy with adequate coverage and diversification."

    def get_funding_timeline(self, agreements: List[Dict]) -> List[Dict]:
        """Build timeline of funding events (expirations, renewals, announcements)."""
        events = []
        now = datetime.utcnow()

        for ag in agreements:
            partner = ag.get("partner_name", "Unknown")
            ag_type = ag.get("agreement_type", "unknown")
            amount = ag.get("committed_amount", 0) or 0
            announced = ag.get("announced_date")
            expiration = ag.get("expiration_date") or ag.get("expiration")

            if announced:
                try:
                    ann_date = datetime.strptime(str(announced)[:10], "%Y-%m-%d")
                    events.append({
                        "date": str(announced)[:10],
                        "type": "announcement",
                        "partner": partner,
                        "amount_m": amount,
                        "description": f"{partner} {ag_type} announced - ${amount:.0f}M",
                        "days_from_now": (ann_date - now).days,
                        "is_future": ann_date > now,
                    })
                except:
                    pass

            if expiration:
                try:
                    exp_date = datetime.strptime(str(expiration)[:10], "%Y-%m-%d")
                    days = (exp_date - now).days
                    urgency = "critical" if days < 30 else "warning" if days < 90 else "monitor" if days < 180 else "normal"
                    events.append({
                        "date": str(expiration)[:10],
                        "type": "expiration",
                        "partner": partner,
                        "amount_m": amount,
                        "description": f"{partner} {ag_type} expires - ${amount:.0f}M at risk",
                        "days_from_now": days,
                        "urgency": urgency,
                        "is_future": exp_date > now,
                    })
                except:
                    pass

        events.sort(key=lambda x: x["date"])
        return events

    def estimate_origination_coverage(self, snapshot: Dict,
                                       growth_scenarios: Dict[str, float] = None) -> Dict[str, Any]:
        """
        Estimate how long current funding covers origination under different growth scenarios.
        growth_scenarios: dict of scenario_name -> annual_growth_rate
        """
        growth_scenarios = growth_scenarios or {
            "bear": 0.0,
            "base": 0.20,
            "bull": 0.50,
        }

        current_quarterly = snapshot.get("quarterly_origination_m", 1500)
        total_available = snapshot.get("total_available_funding_m", 5000)

        results = {}
        for scenario, growth_rate in growth_scenarios.items():
            # Project forward: when does cumulative origination exhaust funding?
            cumulative = 0
            quarter = 0
            quarterly = current_quarterly
            while cumulative < total_available and quarter < 24:
                quarterly *= (1 + growth_rate / 4)  # Quarterly growth
                cumulative += quarterly
                quarter += 1

            results[scenario] = {
                "growth_assumption": f"{growth_rate * 100:.0f}% annually",
                "quarters_funded": quarter,
                "months_funded": quarter * 3,
                "quarterly_at_exhaustion": round(quarterly, 0),
            }

        return {
            "current_quarterly_origination_m": current_quarterly,
            "total_available_funding_m": total_available,
            "coverage_scenarios": results,
            "current_months_coverage": snapshot.get("months_of_coverage", 0),
        }
