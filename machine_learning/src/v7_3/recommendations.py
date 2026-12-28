"""Phase 5: V7.3 15-Factor Explainable Personalized Recommendation Engine with Sector Diversity.

Key guarantees:
- Strict separation of HARD CONSTRAINTS (currency, budget, emergency reserve, exclusions, business_type)
  from SOFT PREFERENCES (15 transparent, documented factors from config/v73.json).
- Adds 4 new documented factors over V6.6/V7.2: risk_tolerance, income_goal_feasibility,
  seasonal_exposure, and evidence_reliability (total 15 explicit factors).
- Improves sector diversity so Top-N results do not unnecessarily repeat similar business types
  when eligible options exist across distinct sectors.
- Never treats suitability score as probability of profitability.
- Never ranks unsupported financial estimates as verified affordable businesses.
- Explicitly separates discovery-only categories from financially eligible templates.
"""

from __future__ import annotations

import json
from decimal import Decimal as D
from typing import Any

from src.directory import ROOT
from src.v6.engine import catalog as SIMULATED_CATALOG
from src.v6_6.scoring import RecommendationRequestV66
from src.v7_1.recommendations import recommend_v71_with_alternatives

V73_CFG = json.loads((ROOT / "config/v73.json").read_bytes())
WEIGHTS_15: dict[str, float] = V73_CFG["recommendation_weights_15"]
DIVERSITY_CFG: dict[str, Any] = V73_CFG["diversity"]

# Documented domain metadata for the 12 simulated templates (transparent, non-fabricated operational traits)
_RISK_LEVEL: dict[str, str] = {
    "cafe": "medium", "clothes": "low", "fast_food": "medium", "convenience": "low",
    "restaurant": "high", "car_repair": "medium", "bar": "high", "pharmacy": "medium",
    "guest_house": "medium", "clinic": "high", "supermarket": "high", "hotel": "high",
}

_SEASONAL_EXPOSURE: dict[str, float] = {
    # 0.0 = low seasonal swing, 1.0 = high seasonal swing (higher score = more stable)
    "pharmacy": 0.88, "clinic": 0.85, "convenience": 0.82, "supermarket": 0.80,
    "car_repair": 0.78, "clothes": 0.72, "cafe": 0.70, "fast_food": 0.68,
    "restaurant": 0.60, "bar": 0.50, "guest_house": 0.45, "hotel": 0.42,
}


def _risk_tolerance_score(bid: str, user_tol: str | None) -> tuple[float | None, str]:
    if not user_tol:
        return None, "Risk tolerance not specified by user."
    rl = _RISK_LEVEL.get(bid, "medium")
    table = {
        ("low", "low"): (0.95, "Low operational risk aligns with conservative risk tolerance."),
        ("low", "medium"): (0.55, "Moderate operational risk vs conservative risk tolerance."),
        ("low", "high"): (0.20, "High capital/operating risk conflicts with conservative risk tolerance."),
        ("medium", "low"): (0.80, "Lower risk comfortably fits moderate tolerance."),
        ("medium", "medium"): (0.90, "Moderate operational risk aligns well with profile."),
        ("medium", "high"): (0.50, "Higher operating risk requires stronger contingency buffer."),
        ("high", "low"): (0.65, "Lower-risk option available for high-tolerance user."),
        ("high", "medium"): (0.82, "Balanced growth/risk profile fits tolerant entrepreneur."),
        ("high", "high"): (0.85, "Higher-scale option matches risk-tolerant profile (still requires demand validation)."),
    }
    return table.get((user_tol.lower(), rl), (0.65, "Default risk alignment."))


def _income_goal_score(bid: str, target_income: float | None, rec_fin: dict) -> tuple[float | None, str]:
    if target_income is None or target_income <= 0:
        return None, "Monthly income goal not specified."
    sim = SIMULATED_CATALOG.get(bid)
    if not sim:
        return None, "No simulated operating benchmark available."
    # Deterministic illustrative operating benchmark from V6 template:
    # Assume 26 operating days, baseline gross margin proxy vs fixed overhead
    fixed = float(sim["monthly_fixed_cost"])
    startup = float(rec_fin.get("total_required", 0))
    # Conservative illustrative operating profit ceiling proxy = 12% of required capital per month (NOT a prediction!)
    illustrative_cap = max(250.0, startup * 0.12)
    ratio = min(1.0, illustrative_cap / target_income)
    note = (
        f"Illustrative scale check vs ${target_income:,.0f}/mo goal (fixed overhead ~${fixed:,.0f}/mo; NOT a profitability prediction)."
    )
    return round(ratio, 3), note


def recommend_v73(req: RecommendationRequestV66) -> dict[str, Any]:
    """Run V7.3 15-factor explainable personalized ranking with sector diversity and full audit metadata."""
    # Request full eligible pool (up to 12) so 15-factor re-ranking & diversity select the best Top-N
    pool_req = RecommendationRequestV66(
        profile=req.profile,
        top_n=10,
        weights=req.weights,
        cheap=req.cheap,
    )
    base = recommend_v71_with_alternatives(pool_req)
    p = req.profile
    raw_rows = list(base.get("recommendations", []))
    target_inc = float(p.expected_monthly_income) if p.expected_monthly_income is not None else None
    risk_tol = getattr(p, "risk_tolerance", None)

    enriched: list[dict[str, Any]] = []
    for r in raw_rows:
        bid = r["business_id"]
        sim = SIMULATED_CATALOG.get(bid, {})
        fc = r.get("factor_contributions", {})

        # Map existing 11 V6.6 factors + compute 4 new V7.3 factors = 15 transparent factors
        risk_val, risk_note = _risk_tolerance_score(bid, risk_tol)
        inc_val, inc_note = _income_goal_score(bid, target_inc, r["financial"])
        seas_val = _SEASONAL_EXPOSURE.get(bid, 0.65)
        ev_cov_pct = float(r.get("evidence_coverage_pct", 50.0))
        ev_rel_val = round(min(1.0, ev_cov_pct / 100.0), 3)

        def _norm(key: str) -> tuple[float | None, str]:
            c = fc.get(key, {})
            if not c or not c.get("available"):
                return None, c.get("explanation", "Not provided / unavailable.")
            rs = c.get("raw_score")
            if rs is not None:
                return round(min(1.0, max(0.0, float(rs))), 3), c.get("explanation", "")
            w = float(c.get("weight", 1.0)) or 1.0
            pts = float(c.get("contribution_points", 0.0))
            return round(min(1.0, max(0.0, pts / w)), 3), c.get("explanation", "")

        prem_val = (0.90 if p.premises == "own" else 0.65) if p.premises else None
        prem_note = f"Premises: {p.premises}" if p.premises else "Premises ownership not specified."
        equip_val = (0.85 if p.equipment else None)
        equip_note = f"Existing equipment provided: {', '.join(p.equipment[:3])}" if p.equipment else "Existing equipment not specified."

        raw_15: dict[str, tuple[float | None, str]] = {
            "financial_feasibility": _norm("financial_feasibility"),
            "skill_compatibility": _norm("skills"),
            "experience_compatibility": _norm("experience"),
            "location_suitability": _norm("location_compatibility"),
            "working_time_compatibility": _norm("working_hours"),
            "category_preferences": _norm("preferences"),
            "premises_availability": (prem_val, prem_note),
            "equipment_availability": (equip_val, equip_note),
            "risk_tolerance": (risk_val, risk_note),
            "recorded_competition": _norm("competition_evidence"),
            "market_evidence": _norm("market_evidence"),
            "income_goal_feasibility": (inc_val, inc_note),
            "operational_complexity": _norm("business_complexity"),
            "seasonal_exposure": (seas_val, "Cambodia wet/dry season exposure stability proxy (illustrative)."),
            "evidence_reliability": (ev_rel_val, f"Observed/provided evidence covers {ev_cov_pct:.1f}% of weighted inputs."),
        }

        avail_w = sum(WEIGHTS_15[k] for k, (v, _) in raw_15.items() if v is not None)
        breakdown_15: dict[str, Any] = {}
        weighted_sum = 0.0
        for k, w in WEIGHTS_15.items():
            val, detail = raw_15[k]
            if val is not None and avail_w > 0:
                eff_w = round((w / avail_w) * 100.0, 2)
                pts = round(val * eff_w, 2)
                weighted_sum += pts
                breakdown_15[k] = {
                    "available": True,
                    "raw_score": val,
                    "configured_weight": w,
                    "effective_weight": eff_w,
                    "contribution_points": pts,
                    "detail": detail,
                }
            else:
                breakdown_15[k] = {
                    "available": False,
                    "raw_score": None,
                    "configured_weight": w,
                    "effective_weight": 0.0,
                    "contribution_points": 0.0,
                    "detail": detail,
                }

        suit_score = round(min(100.0, max(0.0, weighted_sum)), 2)
        req_skills = list(sim.get("skills", []))
        user_skills = {s.lower() for s in (p.skills or [])}
        missing_reqs = [f"Skill: {sk}" for sk in req_skills if sk.lower() not in user_skills]
        if p.premises is None:
            missing_reqs.append("Premises choice (own vs rent) not confirmed")
        if p.experience_years is None:
            missing_reqs.append("Years of business experience not provided")

        reasons_for = list(r.get("advantages", []))
        if req_skills and any(sk.lower() in user_skills for sk in req_skills):
            reasons_for.append("Matches entrepreneur's stated skills.")
        if p.premises == "own":
            reasons_for.append("Own premises reduces monthly fixed rent burden.")

        reasons_against = list(r.get("disadvantages", []))
        if missing_reqs:
            reasons_against.append(f"Missing inputs/requirements: {', '.join(missing_reqs[:2])}.")
        if _RISK_LEVEL.get(bid) == "high":
            reasons_against.append("Higher operating complexity and fixed-cost exposure.")

        enriched.append(
            r
            | {
                "engine": "7.3",
                "suitability_score": suit_score,
                "suitability_disclaimer": "Explainable multi-factor suitability score — NOT a probability of business success or profitability.",
                "score_breakdown_15": breakdown_15,
                "required_skills": req_skills,
                "missing_requirements": missing_reqs,
                "reasons_for": reasons_for,
                "reasons_against": reasons_against,
                "risk_level": _RISK_LEVEL.get(bid, "medium"),
                "seasonal_stability_index": seas_val,
                "financial_assumptions": {
                    "currency": "USD",
                    "evidence_status": "SIMULATED",
                    "working_capital_months": p.working_capital_months,
                    "premises": p.premises or "rent",
                    "note": "All startup and operating template costs are illustrative USD simulations.",
                },
                "source_references": r.get("citations", []),
                "suggested_next_actions": [
                    f"Validate real local rent and supplier quotes for {r['business_name']} in {p.province or 'your province'}.",
                    "Run a conservative -20% revenue stress test before committing capital.",
                    f"Build a 17-section business plan for {r['business_name']} using V7/V7.3 planning tools.",
                ],
                "diversity_penalty_applied": 0.0,
            }
        )

    # Sort by suitability_score (or required capital when cheap=True), then apply transparent sector diversity
    if req.cheap:
        enriched.sort(key=lambda x: (x["financial"]["total_required"], -x["suitability_score"], x["business_id"]))
    else:
        enriched.sort(key=lambda x: (-x["suitability_score"], x["business_id"]))

    # Greedy diversity-aware Top-N selection (penalize repeating the exact same sector when other eligible sectors exist)
    penalty_step = float(DIVERSITY_CFG.get("same_sector_penalty_after_first", 4.0))
    selected: list[dict[str, Any]] = []
    remaining = list(enriched)
    sector_counts: dict[str, int] = {}
    while remaining and len(selected) < req.top_n:
        if req.cheap:
            pick = remaining.pop(0)
        else:
            best_idx = 0
            best_adj = -1e9
            for idx, cand in enumerate(remaining):
                sec = cand.get("category", "Other")
                pen = penalty_step * sector_counts.get(sec, 0)
                adj = cand["suitability_score"] - pen
                if adj > best_adj:
                    best_adj = adj
                    best_idx = idx
            pick = remaining.pop(best_idx)
            sec = pick.get("category", "Other")
            pick["diversity_penalty_applied"] = round(penalty_step * sector_counts.get(sec, 0), 2)
        sec = pick.get("category", "Other")
        sector_counts[sec] = sector_counts.get(sec, 0) + 1
        selected.append(pick)

    for rank_i, item in enumerate(selected, 1):
        item["rank"] = rank_i
        item["alternative_businesses"] = [
            {"business_id": alt["business_id"], "business_name": alt["business_name"], "category": alt["category"]}
            for alt in selected
            if alt["business_id"] != item["business_id"]
        ][:3]

    return base | {
        "engine": "7.3",
        "scoring_paradigm": "deterministic_15_factor_personalized_rules_with_diversity",
        "profitability_prediction_enabled": False,
        "requested_count": req.top_n,
        "returned_count": len(selected),
        "eligible_count": len(enriched),
        "distinct_sectors_returned": len({r.get("category") for r in selected}),
        "recommendations": selected,
        "discovery_only_categories": base.get("matching_discoverable_categories", []),
        "weights_15": WEIGHTS_15,
    }
