"""Phase 11: Explainable AI Business Plan Quality Score (10 Configurable Criteria).

- Reads transparent experimental weights from config/v71.json.
- Computes actual score from real project/plan/financial/market/swot/roadmap state (NEVER hardcoded).
- Explicitly reports score breakdown, missing information checklist, and improvement suggestions.
- NEVER calls document completeness a business success probability.
"""

from __future__ import annotations

import json
import math
from typing import Any

from src.directory import ROOT
from src.v7.validation.schemas import SECTION_KEYS

_V71_CFG = json.loads((ROOT / "config/v71.json").read_bytes())
DEFAULT_QUALITY_WEIGHTS: dict[str, float] = {
    k: float(v) for k, v in _V71_CFG["plan_quality_weights"].items()
}


def validate_quality_weights(weights: dict[str, float]) -> dict[str, float]:
    expected = set(DEFAULT_QUALITY_WEIGHTS)
    if set(weights) != expected:
        raise ValueError(f"Quality weights must specify exact keys: {sorted(expected)}")
    if any(not math.isfinite(v) or v < 0 for v in weights.values()):
        raise ValueError("All quality weights must be finite and non-negative")
    total = sum(weights.values())
    if abs(total - 100.0) > 1e-6:
        raise ValueError(f"Quality weights must sum to 100 (got {total})")
    return weights


def compute_business_plan_quality_score(
    project: dict,
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Evaluate business plan document completeness & internal rigor with transparent factor contributions."""
    w = validate_quality_weights(weights) if weights is not None else dict(DEFAULT_QUALITY_WEIGHTS)
    d = project.get("data") or {}
    plan = project.get("plan") or {}
    sections = plan.get("sections") or {}
    fin = project.get("financial") or {}
    mkt = project.get("market") or {}
    swot = project.get("swot") or {}
    sup = project.get("suppliers") or {}
    roadmap = project.get("roadmap") or {}
    comp = project.get("completeness") or {"completeness_pct": 0.0, "missing": []}

    fin_ok = fin.get("status") == "COMPUTED"
    missing_checklist: list[dict[str, str]] = []
    suggestions: list[str] = []

    # 1. Information Completeness (profile & wizard fields filled)
    info_ratio = max(0.0, min(1.0, float(comp.get("completeness_pct", 0.0)) / 100.0))
    for mf in comp.get("missing", []):
        missing_checklist.append({"field": mf, "category": "profile_information", "action": f"Provide '{mf}' in the wizard or project settings."})

    # 2. Financial Consistency (computed, reconciled across all 3 scenarios, matching section, non-empty products)
    if fin_ok:
        reconciled = all(
            fin["scenarios"][sc]["cash_flow_reconciled"]
            for sc in ("conservative", "base", "optimistic")
        )
        sec_fin = (sections.get("financial_plan") or {}).get("structured") or {}
        sec_match = (not sec_fin) or (sec_fin.get("capital_summary") == fin.get("capital_summary"))
        has_products = len(fin.get("products") or []) > 0
        fin_ratio = (0.45 if reconciled else 0.0) + (0.30 if sec_match else 0.0) + (0.25 if has_products else 0.0)
        if not has_products:
            missing_checklist.append({"field": "products", "category": "financial", "action": "Add at least one product or service with selling price and unit cost."})
            suggestions.append("Add specific products/services and expected daily sales in Step 6 to enable break-even calculations.")
    else:
        fin_ratio = 0.0
        missing_checklist.append({"field": "financial_assumptions", "category": "financial", "action": "Complete startup costs, monthly expenses, and product pricing."})
        suggestions.append("Enter startup costs and monthly operating expenses to unlock deterministic 12-month cash flow projections.")

    # 3. Evidence Coverage (Census, MoC, OSM, GPS radius, financial source quality, RAG citations)
    ev_checks = [
        bool((mkt.get("economic_census_2022") or {}).get("total_establishments")),
        bool(mkt.get("moc_registered_layer")),
        bool(mkt.get("osm_mapped_layer")),
        bool((mkt.get("radius_analysis") or {}).get("coordinates_provided")),
        fin_ok and fin.get("evidence_status") == "USER_PROVIDED",
        len(((sections.get("references_assumptions") or {}).get("structured") or {}).get("rag_evidence_citations") or []) > 0,
    ]
    ev_ratio = sum(ev_checks) / len(ev_checks)
    if not (mkt.get("radius_analysis") or {}).get("coordinates_provided"):
        missing_checklist.append({"field": "gps_coordinates", "category": "market_evidence", "action": "Optional: add verified site GPS coordinates for street-radius OSM competitor counts."})
        suggestions.append("Provide exact site coordinates (if a physical location is selected) to run 500m–5km mapped competitor radius analysis.")
    if fin_ok and fin.get("evidence_status") == "SIMULATED":
        suggestions.append("Replace simulated template cost figures with at least 3 real vendor quotations.")

    # 4. Missing Assumptions Clarity (explicitly tracks missing fields & non-forecast disclaimer)
    missing_tracked = isinstance(plan.get("missing_information"), list)
    has_disclaimer = bool(fin.get("disclaimer")) or bool((sections.get("conclusion") or {}).get("structured", {}).get("disclaimer"))
    clar_ratio = (0.5 if missing_tracked else 0.0) + (0.5 if has_disclaimer else 0.0)

    # 5. Market Research Completeness (market section + competitor notes + target customers)
    mkt_checks = [
        bool(mkt.get("economic_census_2022")),
        bool(d.get("target_customers")),
        bool(d.get("competitor_notes")),
        "market_analysis" in sections and "competitor_analysis" in sections,
    ]
    mkt_ratio = sum(mkt_checks) / len(mkt_checks)
    if not d.get("competitor_notes"):
        missing_checklist.append({"field": "competitor_notes", "category": "market_research", "action": "Add field observations about nearby direct and indirect competitors."})
        suggestions.append("Visit the target area and document local competitor pricing, foot traffic, and service gaps.")

    # 6. Operational Preparation (premises, working hours, equipment, supplier quotes, roadmap)
    op_checks = [
        bool(d.get("available_premises")),
        d.get("working_hours_per_week") is not None,
        bool(d.get("existing_equipment")) or bool((d.get("financial_assumptions") or {}).get("equipment")),
        len(sup.get("quotation_worksheet") or []) > 0,
        bool(roadmap.get("tasks")),
    ]
    op_ratio = sum(op_checks) / len(op_checks)
    if not (sup.get("quotation_worksheet") or []):
        missing_checklist.append({"field": "supplier_quotes", "category": "operations", "action": "Collect written quotations from at least 2–3 local suppliers."})
        suggestions.append("Enter verified supplier quotations in the Supplier Planning worksheet to ground equipment and inventory budgets.")

    # 7. Customer Validation Preparation (customer problems, USP, validation questions in plan)
    cust_sec = (sections.get("customer_analysis") or {}).get("structured") or {}
    cv_checks = [
        bool(d.get("target_customers")),
        bool(d.get("customer_problems")),
        bool(d.get("unique_selling_proposition")),
        len(cust_sec.get("validation_questions") or []) >= 3,
    ]
    cv_ratio = sum(cv_checks) / len(cv_checks)
    if not d.get("customer_problems") or not d.get("unique_selling_proposition"):
        suggestions.append("Define concrete customer problems and your unique selling proposition, then validate them via 20–30 customer interviews.")

    # 8. Risk Identification (SWOT populated + risk_management section + stress tests)
    risk_sec = (sections.get("risk_management") or {}).get("structured") or {}
    risk_checks = [
        len(swot.get("threats") or []) >= 1 and len(swot.get("weaknesses") or []) >= 1,
        len(risk_sec.get("risks") or []) >= 4,
        fin_ok and len(fin.get("stress_tests") or {}) >= 8,
    ]
    risk_ratio = sum(risk_checks) / len(risk_checks)

    # 9. Reference Completeness (data sources + model limitations documented)
    ref_sec = (sections.get("references_assumptions") or {}).get("structured") or {}
    ref_checks = [
        len(ref_sec.get("data_sources") or []) >= 3,
        len(ref_sec.get("model_limitations") or []) >= 2,
    ]
    ref_ratio = sum(ref_checks) / len(ref_checks)

    # 10. Document Consistency (all 17 sections present with non-empty narratives & matching language)
    present_17 = sum(1 for k in SECTION_KEYS if k in sections and bool(sections[k].get("narrative")))
    doc_ratio = present_17 / len(SECTION_KEYS) if SECTION_KEYS else 0.0

    raw_scores = {
        "information_completeness": round(info_ratio, 4),
        "financial_consistency": round(fin_ratio, 4),
        "evidence_coverage": round(ev_ratio, 4),
        "missing_assumptions_clarity": round(clar_ratio, 4),
        "market_research_completeness": round(mkt_ratio, 4),
        "operational_preparation": round(op_ratio, 4),
        "customer_validation_preparation": round(cv_ratio, 4),
        "risk_identification": round(risk_ratio, 4),
        "reference_completeness": round(ref_ratio, 4),
        "document_consistency": round(doc_ratio, 4),
    }

    breakdown = {}
    total_score = 0.0
    for key, wt in w.items():
        r = raw_scores[key]
        pts = round(wt * r, 2)
        total_score += pts
        breakdown[key] = {
            "weight": wt,
            "raw_score_pct": round(r * 100.0, 1),
            "contribution_points": pts,
            "status": "STRONG" if r >= 0.80 else "MODERATE" if r >= 0.50 else "NEEDS_WORK",
        }

    overall = round(min(100.0, total_score), 1)
    tier = "COMPREHENSIVE_DRAFT" if overall >= 80 else "WORKABLE_DRAFT" if overall >= 60 else "PRELIMINARY_DRAFT"

    return {
        "project_id": project.get("id"),
        "overall_quality_score": overall,
        "quality_tier": tier,
        "experimental_weights": w,
        "breakdown": breakdown,
        "summary_pillars": {
            "business_plan_completeness": round(doc_ratio * 100.0, 1),
            "financial_information": round(fin_ratio * 100.0, 1),
            "market_evidence": round(ev_ratio * 100.0, 1),
            "operational_preparation": round(op_ratio * 100.0, 1),
        },
        "missing_information_checklist": missing_checklist,
        "improvement_suggestions": suggestions[:8],
        "disclaimer": (
            "Experimental document-completeness and internal-consistency score (0–100) using configurable weights. "
            "NOT a business success probability and NOT a scientifically validated investment rating."
        ),
    }
