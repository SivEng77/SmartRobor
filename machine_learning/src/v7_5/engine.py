"""Phases 4–8 & 14: SmartRobor AI V7.5.1 10-Stage Multi-Stage Recommendation Engine,
15-Factor Personalized Scoring, Verified Equipment Deductions, MMR Diversity Reranking,
Claim-Level Evidence Verification & Structured Empty-Result Handling.

10 Explicit Pipeline Stages:
  Stage 1: User profile validation & provenance enrichment
  Stage 2: Candidate business retrieval (52 documented Cambodian contexts within 115-category taxonomy)
  Stage 3: Hard eligibility constraints (strict priority: ELIGIBLE / CONDITIONALLY_ELIGIBLE / INSUFFICIENT_INFORMATION / INELIGIBLE)
  Stage 4: Personalized 15-factor suitability scoring (capital-scale aware, zero inflation for missing evidence)
  Stage 5: Market and geographic evidence analysis (OSM + MoC + Economic Census 2022)
  Stage 6: Fast Exact-Decimal financial feasibility with verified owned-equipment deductions & 8 operating configs
  Stage 7: Explainable 12-category risk assessment (business risk vs data uncertainty)
  Stage 8: Explainable MMR diversity-aware Top-N reranking (0% duplicates, reduced concentration)
  Stage 9: Explanation generation & Claim-Level Evidence Verification
  Stage 10: Final factual, financial & empty-result status validation
"""

from __future__ import annotations

import json
import math
import time
import uuid
from typing import Any

from src.core.paths import resolve_project_root
from src.v5.screening import census as census_map
from src.v6_5.data import normalize
from src.v6_6.rag import EvidenceSearchRequestV66
from src.v7_3.rag_v73 import search_evidence_v73
from src.v7_5 import ENGINE_NAME, PROFITABILITY_PREDICTION_ENABLED, VERSION
from src.v7_5.catalog import (
    build_v75_opportunities,
    catalog_v75_summary,
    compute_equipment_deductions,
    resolve_operating_configuration,
)
from src.v7_5.evidence import build_and_verify_recommendation_claims
from src.v7_5.financial_scenarios import compute_fast_screening_metrics
from src.v7_5.location_market import analyze_location_market
from src.v7_5.profiling import UserProfileV75, validate_and_enrich_profile
from src.v7_5.risk_compare_plan import assess_business_risks

ROOT = resolve_project_root()
V75_CFG = json.loads((ROOT / "config/v75.json").read_text(encoding="utf-8"))
DEFAULT_WEIGHTS_15: dict[str, float] = dict(V75_CFG["weights_15"])
DIVERSITY_CFG: dict[str, Any] = dict(V75_CFG["diversity"])

RECOMMENDATION_STATUSES = (
    "RECOMMENDATIONS_AVAILABLE",
    "PARTIAL_RECOMMENDATIONS",
    "CLARIFICATION_REQUIRED",
    "NO_AFFORDABLE_BUSINESS",
    "CONSTRAINT_CONFLICT",
    "INSUFFICIENT_EVIDENCE",
)


def validate_v75_weights(weights: dict[str, float] | None) -> dict[str, float]:
    if weights is None:
        return dict(DEFAULT_WEIGHTS_15)
    expected = set(DEFAULT_WEIGHTS_15)
    if set(weights) != expected:
        raise ValueError(f"weights must define exact 15 keys: {sorted(expected)}")
    if any(not math.isfinite(v) or v < 0 for v in weights.values()):
        raise ValueError("All weights must be finite and non-negative.")
    total = sum(weights.values())
    if abs(total - 100.0) > 1e-4:
        raise ValueError(f"15-factor weights must sum to 100.0 (got {total:.4f}).")
    return {k: float(v) for k, v in weights.items()}


def _matches_category_list(opp: dict[str, Any], raw_items: list[str]) -> bool:
    if not raw_items:
        return False
    bid = normalize(opp["business_id"])
    tax_id = normalize(opp["taxonomy_id"])
    name_en = normalize(opp["name_en"])
    name_km = normalize(opp["name_km"])
    cat_n = normalize(opp["category"])
    sub_n = normalize(opp["subcategory"])
    bmodel_n = normalize(opp["business_model"])
    for item in raw_items:
        ni = normalize(item)
        if not ni:
            continue
        if ni in (bid, tax_id, name_en, name_km, cat_n, bmodel_n) or ni in name_en or ni in sub_n:
            return True
        if ni in ("food", "beverage", "ម្ហូប", "អាហារ", "ភេសជ្ជៈ") and opp["category"] == "Food and beverage":
            return True
        if ni in ("coffee", "cafe", "កាហ្វេ") and ("coffee" in bid or bid == "cafe" or "drinks" in bid):
            return True
        if ni in ("agriculture", "agri", "កសិកម្ម") and opp["category"] == "Agriculture":
            return True
        if ni in ("technology", "tech", "it", "បច្ចេកវិទ្យា", "អាយធី") and opp["category"] == "Technology":
            return True
        if ni in ("retail", "លក់រាយ") and opp["category"] == "Retail":
            return True
        if ni in ("service", "សេវាកម្ម") and opp["category"] == "Service":
            return True
        if ni in ("automotive", "auto", "repair", "ជួសជុល") and opp["category"] == "Automotive":
            return True
    return False


def _evaluate_hard_constraints(
    opp: dict[str, Any],
    prof_wrap: dict[str, Any],
    fast_fin: dict[str, Any] | None,
) -> tuple[str, list[str], list[str]]:
    """Stage 3: Hard eligibility constraints strictly prioritized over ranking.

    Statuses: ELIGIBLE | CONDITIONALLY_ELIGIBLE | INSUFFICIENT_INFORMATION | INELIGIBLE
    """
    p = prof_wrap["profile"]
    der = prof_wrap["derived"]
    hard_failures: list[str] = []
    conditional_notes: list[str] = []

    # 1. Explicit category/sector exclusion (absolute hard constraint)
    if _matches_category_list(opp, p.get("excluded_categories") or []):
        hard_failures.append("explicitly_excluded_by_user")

    # 2. Zero available working time
    hrs = p.get("available_hours_per_week")
    if hrs is not None and hrs == 0:
        hard_failures.append("insufficient_time_availability_zero_hours")

    # 3. Incompatible operating mode constraint
    user_modes = list(p.get("business_modes") or [])
    if p.get("premises") == "online" and "online" not in user_modes:
        user_modes.append("online")
    if user_modes:
        opp_modes = set(opp["supported_modes"])
        expanded_opp = set(opp_modes)
        if "hybrid" in opp_modes:
            expanded_opp.update({"physical", "online"})
        if not (set(user_modes) & expanded_opp):
            hard_failures.append(f"incompatible_operating_mode (requested {user_modes}, supported {opp['supported_modes']})")

    # 4. Explicit lacked skills vs mandatory non-substitutable skills
    lacked = {normalize(x) for x in (p.get("lacked_skills") or [])}
    mand_skills = {normalize(x) for x in opp["mandatory_skills"]}
    user_doms = set(der["skill_domains"])
    user_toks = set(der["skill_tokens"])
    if lacked:
        if ("cooking" in lacked or "cook" in lacked or "ធ្វើម្ហូប" in lacked) and "cooking" in mand_skills:
            hard_failures.append("explicitly_lacks_mandatory_cooking_skill")
        if ("technical" in lacked or "it" in lacked) and "technical" in mand_skills:
            hard_failures.append("explicitly_lacks_mandatory_technical_skill")
        if lacked & mand_skills:
            hard_failures.append(f"explicitly_lacks_mandatory_skills ({', '.join(sorted(lacked & mand_skills))})")

    # Mandatory licensed professions (pharmacy, clinic) require stated qualification
    if opp["business_id"] in ("pharmacy", "clinic"):
        req_lic = "pharmacy" if opp["business_id"] == "pharmacy" else "medicine"
        if req_lic not in user_toks:
            if user_toks or user_doms:
                hard_failures.append(f"missing_mandatory_license_skill ({req_lic})")
            else:
                conditional_notes.append(f"Requires licensed {req_lic} qualification (not yet confirmed).")
    elif mand_skills and (user_doms or user_toks):
        if not (mand_skills & (user_doms | user_toks)):
            conditional_notes.append(
                f"Requires {', '.join(sorted(mand_skills))} capability (not listed in current skills — training or co-founder needed)."
            )

    # 5. Severe time shortage
    if hrs is not None and hrs > 0 and not opp["time_requirements"]["part_time_feasible"]:
        min_h = opp["time_requirements"]["min_hours_per_week"]
        if hrs < min_h * 0.45:
            hard_failures.append(f"insufficient_time_availability ({hrs:g} hrs/wk vs {min_h} hrs/wk full-time minimum)")
        elif hrs < min_h * 0.75:
            conditional_notes.append(f"Tight schedule ({hrs:g} hrs/wk vs ~{min_h} hrs/wk typical); requires assistant or adjusted hours.")

    # 6. Strict Capital & Currency Hard Constraint (NEVER promote unaffordable to ELIGIBLE!)
    avail_usd = der["available_capital_usd"]
    if der["currency_clarification_required"] or avail_usd is None:
        if hard_failures:
            return "INELIGIBLE", hard_failures, conditional_notes
        return "INSUFFICIENT_INFORMATION", [], conditional_notes + [
            "Budget or currency missing — cannot verify financial affordability yet."
        ]

    if fast_fin is not None:
        req_total = float(fast_fin["total_required_capital_usd"])
        st_min = max(0.0, float(opp["startup_cost_range_usd"]["min"]) - float(fast_fin["existing_equipment_deduction_usd"]))
        if avail_usd < req_total:
            if avail_usd > 0 and avail_usd >= st_min and avail_usd >= req_total * 0.50:
                conditional_notes.append(
                    f"Available capital (${avail_usd:,.2f}) falls ${req_total - avail_usd:,.2f} short of full startup + working capital (${req_total:,.2f}); "
                    f"may become feasible with owned equipment, home setup, or additional savings."
                )
            else:
                hard_failures.append(
                    f"insufficient_available_capital (available ${avail_usd:,.2f} < required ${req_total:,.2f})"
                )

    if hard_failures:
        return "INELIGIBLE", hard_failures, conditional_notes
    if conditional_notes:
        return "CONDITIONALLY_ELIGIBLE", [], conditional_notes
    return "ELIGIBLE", [], []


def _assess_evidence_quality_v75(
    *,
    opp: dict[str, Any],
    prof_wrap: dict[str, Any],
    weighted_coverage_pct: float,
    loc_data: dict[str, Any] | None,
    claim_verification: dict[str, Any],
) -> dict[str, Any]:
    """Phase 8 & 13: Documented evidence quality assessment grounded in claim-level verification."""
    p = prof_wrap["profile"]
    der = prof_wrap["derived"]
    has_gps = p.get("latitude") is not None and p.get("longitude") is not None
    has_prov = bool(p.get("province"))

    obs_osm = loc_data["observed_mapped_businesses_osm"]["province_total_pois"] if loc_data else 0
    obs_moc = loc_data["registered_companies_moc"]["matching_similar_count"] if loc_data else 0

    criteria = {
        "source_reliability": (
            "MIXED_OBSERVED_AND_SIMULATED"
            if opp["evidence_quality"] == "SIMULATED"
            else "MIXED_OBSERVED_AND_ILLUSTRATIVE"
        ),
        "geographic_relevance": (
            "GPS_MICRO_RADIUS_AND_PROVINCE" if has_gps else ("PROVINCE_LEVEL_ONLY" if has_prov else "NATIONAL_UNSPECIFIED")
        ),
        "data_freshness": "OSM 2025 extract; MoC 2024–2025 extract; NIS Economic Census 2022; ISBS 2024",
        "data_completeness": f"{weighted_coverage_pct:.1f}% of weighted scoring factors backed by user/observed inputs",
        "relevant_business_records": f"OSM province POIs={obs_osm:,}; MoC matching registered firms={obs_moc:,}",
        "financial_assumption_quality": f"{opp['evidence_quality']} (0 independently verified field cost surveys)",
        "claim_level_verification": (
            f"{claim_verification['supported_claims']}/{claim_verification['verifiable_claims']} verifiable claims supported "
            f"({claim_verification['directly_supported_observed_claims']} directly observed, {claim_verification['unsupported_claims']} unsupported)"
        ),
    }

    # HIGH is never awarded while startup cost assumptions lack verified Cambodian field price surveys
    if der["available_capital_usd"] is None or weighted_coverage_pct < 30.0:
        level = "INSUFFICIENT"
    elif has_prov and weighted_coverage_pct >= 55.0 and claim_verification["directly_supported_observed_claims"] >= 2:
        level = "MODERATE"
    else:
        level = "LIMITED"

    missing_ev: list[str] = [
        "Field-verified local equipment, inventory, and rent quotes",
        "Direct customer demand / foot-traffic measurements",
    ]
    if not has_prov:
        missing_ev.insert(0, "Target Cambodian province not provided")
    elif not has_gps:
        missing_ev.append("Exact street GPS coordinates for 500m–10km radius analysis")
    if not p.get("skills"):
        missing_ev.append("Entrepreneur skill profile not supplied")
    if p.get("business_experience_years") is None:
        missing_ev.append("Years of business experience not supplied")

    return {
        "level": level,
        "why_not_high": (
            "Evidence level is capped at MODERATE until startup cost templates are backed by verified "
            "Cambodian field price surveys and local customer demand observations."
        ),
        "arbitrary_confidence_percentage_used": False,
        "criteria": criteria,
        "sources_used": opp["evidence_sources"],
        "data_collection_period": "2022–2026 (Economic Census 2022, ISBS 2024, MoC 2024–2025, OSM 2025)",
        "geographic_coverage": (
            f"{p['province']} ({'GPS + province' if has_gps else 'province-level'})"
            if has_prov
            else "All 25 Cambodian jurisdictions (province not selected)"
        ),
        "known_limitations": [
            "Startup and monthly costs are simulated/illustrative USD assumptions, not real-time vendor quotes.",
            "MoC records lack GPS and active operating verification; OSM crowdsourced mapping is sparser in rural provinces.",
            "Suitability score reflects multi-factor profile fit, NOT probability of business success or profit.",
        ],
        "explicit_assumptions": [
            f"Financial baseline: {opp['evidence_quality']}",
            f"Working capital horizon: {opp['working_capital_requirements']['recommended_months']} months",
        ],
        "missing_evidence": missing_ev,
    }


def evaluate_single_candidate_v75(
    opp: dict[str, Any],
    prof_wrap: dict[str, Any],
    *,
    weights: dict[str, float] | None = None,
    location_cache: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run Stages 3–7 & 9 on a single business opportunity candidate."""
    w = validate_v75_weights(weights)
    p = prof_wrap["profile"]
    der = prof_wrap["derived"]
    avail_usd = der["available_capital_usd"]
    budget_usd = der["investment_budget_usd"]
    reserve_usd = der["emergency_reserve_usd"] or 0.0

    # Phase 3: Operating configuration & verified owned-equipment deduction
    op_cfg = resolve_operating_configuration(
        opp,
        premises=p.get("premises"),
        business_modes=p.get("business_modes"),
        operating_configuration=p.get("operating_configuration"),
        work_commitment=der["effective_work_commitment"],
    )
    eq_ded = compute_equipment_deductions(
        opp,
        p.get("existing_equipment"),
        has_internet=p.get("has_internet"),
        has_vehicle=p.get("has_vehicle"),
    )

    # Stage 5: Market & Geographic Evidence Analysis (cached per province+osm_key)
    prov = p.get("province")
    loc_data: dict[str, Any] | None = None
    if prov:
        cache_key = f"{prov}|{p.get('latitude')}|{p.get('longitude')}|{opp['osm_category_key']}"
        if location_cache is not None and cache_key in location_cache:
            loc_data = location_cache[cache_key]
        else:
            loc_data = analyze_location_market(
                province=prov,
                district=p.get("district"),
                commune=p.get("commune"),
                latitude=p.get("latitude"),
                longitude=p.get("longitude"),
                radius_m=1000,
                business_id=opp["business_id"],
            )
            if location_cache is not None:
                location_cache[cache_key] = loc_data

    # Stage 6: Fast Exact-Decimal Financial Feasibility (with equipment deductions & operating config)
    fast_fin = compute_fast_screening_metrics(
        opp=opp,
        investment_budget_usd=budget_usd,
        emergency_reserve_usd=reserve_usd,
        premises_effective=op_cfg["premises_effective"],
        rent_factor=op_cfg["rent_factor"],
        deposit_factor=op_cfg["deposit_factor"],
        equipment_deduction_usd=eq_ded["total_deduction_usd"],
        operating_configuration=op_cfg["configuration"],
    )

    # Stage 3: Hard Eligibility Constraints
    elig_status, hard_failures, cond_notes = _evaluate_hard_constraints(
        opp, prof_wrap, fast_fin if avail_usd is not None else None
    )

    # Stage 4: 15-Factor Explainable Personalized Scoring (Capital-scale aware + Zero missing-evidence inflation)
    raw_15: dict[str, tuple[float | None, str]] = {}
    startup_req = fast_fin["startup_cost_usd"]
    total_req = fast_fin["total_required_capital_usd"]
    wc_req = fast_fin["working_capital_usd"]
    user_modes = list(p.get("business_modes") or [])
    prefers_lean = (
        der["effective_work_commitment"] == "part_time"
        or "online" in user_modes
        or "home_based" in user_modes
        or p.get("premises") in ("home", "online")
    )

    # 1. budget_compatibility (V7.5.1 capital-scale sweet-spot curve prevents tiny businesses from dominating $10k-$50k users!)
    if avail_usd is not None and total_req > 0:
        ratio = avail_usd / total_req
        if ratio < 1.0:
            b_sc = round(max(0.05, 0.45 * ratio), 4)
        elif ratio <= 3.5:
            # Sweet spot: 1.0x -> 0.72, 1.5x -> 0.90, 2.5x -> 0.98
            b_sc = round(min(1.0, 0.72 + 0.28 * (1.0 - math.exp(-1.8 * (ratio - 1.0)))), 4)
        elif prefers_lean:
            b_sc = round(max(0.78, 0.96 - 0.02 * math.log2(max(1.0, ratio / 3.5))), 4)
        else:
            # Gently taper down for oversized capital mismatch (e.g., $50k budget vs $75 errand business)
            b_sc = round(max(0.42, 0.96 - 0.14 * math.log2(max(1.0, ratio / 3.5))), 4)
        raw_15["budget_compatibility"] = (
            b_sc,
            f"Available ${avail_usd:,.2f} vs modeled required ${total_req:,.2f} (ratio {ratio:.2f}x; config: {op_cfg['configuration']}; owned-equipment savings: ${eq_ded['total_deduction_usd']:,.2f}).",
        )
    else:
        raw_15["budget_compatibility"] = (None, "Unavailable: investment budget or currency not supplied.")

    # 2. working_capital_adequacy
    if avail_usd is not None:
        explicit_wc = der["available_working_capital_usd"]
        post_startup_cash = explicit_wc if explicit_wc is not None else max(0.0, avail_usd - startup_req)
        if wc_req > 0:
            wc_ratio = post_startup_cash / wc_req
            wc_sc = round(min(1.0, 0.20 + 0.80 * (1.0 - math.exp(-1.3 * wc_ratio))), 4) if wc_ratio > 0 else 0.05
        else:
            wc_sc = 0.90
        raw_15["working_capital_adequacy"] = (
            wc_sc,
            f"Post-launch operating buffer ${post_startup_cash:,.2f} vs recommended {opp['working_capital_requirements']['recommended_months']}m working capital ${wc_req:,.2f}.",
        )
    else:
        raw_15["working_capital_adequacy"] = (None, "Unavailable: budget not supplied.")

    # 3. skill_compatibility (sharper separation between exact skill match vs domain match vs unrelated)
    user_doms = set(der["skill_domains"])
    user_toks = set(der["skill_tokens"])
    req_doms = set(opp["skill_domains"])
    req_toks = {normalize(x) for x in opp["required_skills"]}
    if user_doms or user_toks:
        import re as _re
        def _tmatch(rt: str, ut: str) -> bool:
            if rt.isascii() and len(rt) <= 3:
                return bool(_re.search(rf"\b{_re.escape(rt)}\b", ut))
            if ut.isascii() and len(ut) <= 3:
                return bool(_re.search(rf"\b{_re.escape(ut)}\b", rt))
            return rt in ut or ut in rt
        tok_hits = sum(1 for rt in req_toks if any(_tmatch(rt, ut) for ut in user_toks))
        dom_hits = len(user_doms & req_doms)
        if tok_hits > 0:
            sk_sc = round(min(1.0, 0.82 + 0.09 * tok_hits + 0.04 * dom_hits), 4)
            sk_note = f"Strong direct skill alignment ({tok_hits} matched skill(s), {dom_hits} domain overlap)."
        elif dom_hits > 0:
            sk_sc = round(min(0.76, 0.56 + 0.10 * dom_hits), 4)
            sk_note = f"Compatible skill domain overlap: {', '.join(sorted(user_doms & req_doms))}."
        else:
            sk_sc = 0.18
            sk_note = f"No direct overlap with required skills ({', '.join(opp['required_skills'][:3])})."
        raw_15["skill_compatibility"] = (sk_sc, sk_note)
    else:
        raw_15["skill_compatibility"] = (None, "Unavailable: entrepreneur skills not supplied.")

    # 4. experience_compatibility
    exp_yrs = p.get("business_experience_years")
    if exp_yrs is not None:
        rec_exp = opp["recommended_experience_years"]
        if exp_yrs >= rec_exp:
            ex_sc = 1.0 if exp_yrs >= rec_exp + 1.0 else 0.90
        else:
            gap = rec_exp - exp_yrs
            ex_sc = round(max(0.25, (0.88 if opp["complexity"] == "LOW" else 0.80) - 0.18 * gap), 4)
        raw_15["experience_compatibility"] = (
            ex_sc,
            f"{exp_yrs:g} yrs experience vs ~{rec_exp:g} yrs recommended ({opp['complexity']} complexity).",
        )
    else:
        raw_15["experience_compatibility"] = (None, "Unavailable: business experience not supplied.")

    # 5. personal_interest
    prefs = list(p.get("preferred_categories") or []) + list(p.get("industry_interests") or [])
    if prefs:
        if _matches_category_list(opp, prefs):
            pi_sc, pi_note = 1.00, "Directly matches stated industry interest or preferred category."
        else:
            pi_sc, pi_note = 0.20, "Outside stated preferred categories/interests."
        raw_15["personal_interest"] = (pi_sc, pi_note)
    else:
        raw_15["personal_interest"] = (None, "Unavailable: industry interests/preferences not supplied.")

    # 6. time_availability
    hrs = p.get("available_hours_per_week")
    commit = der["effective_work_commitment"]
    if hrs is not None or commit is not None:
        min_h = opp["time_requirements"]["min_hours_per_week"]
        pt_ok = opp["time_requirements"]["part_time_feasible"]
        if hrs is not None:
            t_sc = round(min(1.0, 0.30 + 0.70 * (hrs / max(1.0, float(min_h)))), 4)
        else:
            t_sc = 0.88 if (commit == "full_time" or pt_ok) else 0.40
        if commit == "part_time":
            t_sc = max(t_sc, 0.90) if pt_ok else min(t_sc, 0.30)
        raw_15["time_availability"] = (
            round(max(0.15, min(1.0, t_sc)), 4),
            f"Schedule ({commit or 'unspecified'}, {hrs if hrs is not None else '?'} hrs/wk) vs ~{min_h} hrs/wk baseline (part-time feasible: {pt_ok}).",
        )
    else:
        raw_15["time_availability"] = (None, "Unavailable: working hours and commitment not supplied.")

    # 7. location_suitability
    if prov:
        est = float((census_map().get(prov) or {}).get("total_establishments") or 0)
        urban_idx = min(1.0, math.log1p(est) / math.log1p(160000))
        align = 1.0 - abs(urban_idx - opp["urban_affinity"]) * 0.55
        gps_b = 0.06 if (p.get("latitude") is not None and p.get("longitude") is not None) else 0.0
        loc_sc = round(max(0.35, min(0.92, align * 0.84 + gps_b)), 4)
        raw_15["location_suitability"] = (
            loc_sc,
            f"Provincial scale alignment for {prov} (Economic Census establishments={int(est):,}; {'GPS verified' if gps_b else 'province-level only'}).",
        )
    else:
        raw_15["location_suitability"] = (None, "Unavailable: province not supplied.")

    # 8. competition_conditions (never equates 0 peers with automatic opportunity)
    if loc_data is not None:
        gps_a = loc_data["observed_mapped_businesses_osm"]["gps_radius_analysis"]
        if gps_a is not None:
            c_cnt = gps_a["nearby_competitors_osm"]
            tot_p = gps_a["nearby_total_mapped_pois_osm"]
            if tot_p == 0:
                comp_sc, comp_note = 0.45, "0 mapped OSM records near GPS; incomplete map coverage — NOT proof of low competition."
            elif c_cnt == 0:
                comp_sc, comp_note = 0.55, f"0 mapped peers among {tot_p} OSM POIs within 1km; field-check for unmapped competitors."
            elif c_cnt <= 5:
                comp_sc, comp_note = 0.72, f"{c_cnt} mapped peers within 1km indicate established category without extreme density."
            elif c_cnt <= 15:
                comp_sc, comp_note = 0.58, f"{c_cnt} mapped peers within 1km; strong differentiation needed."
            else:
                comp_sc, comp_note = 0.42, f"{c_cnt} mapped peers within 1km indicate dense mapped competition."
        else:
            c_cnt = loc_data["observed_mapped_businesses_osm"]["province_same_category_pois"] or 0
            if c_cnt == 0:
                comp_sc, comp_note = 0.45, f"0 mapped OSM '{opp['osm_category_key']}' peers in {prov} — sparse map coverage, NOT automatic demand."
            elif c_cnt <= 15:
                comp_sc, comp_note = 0.70, f"{c_cnt} mapped OSM peers in {prov}."
            elif c_cnt <= 80:
                comp_sc, comp_note = 0.60, f"{c_cnt} mapped OSM peers in {prov}; active market presence."
            else:
                comp_sc, comp_note = 0.46, f"{c_cnt} mapped OSM peers in {prov}; high provincial concentration."
        raw_15["competition_conditions"] = (comp_sc, comp_note)
    else:
        raw_15["competition_conditions"] = (None, "Unavailable: location not supplied.")

    # 9. market_evidence (capped neutrally at 0.58 because buyer demand is unobserved)
    if loc_data is not None:
        moc_n = loc_data["registered_companies_moc"]["matching_similar_count"]
        cen_n = loc_data["estimated_geographic_context_census_2022"]["province_establishments_2022"] or 0
        me_sc = 0.58 if (moc_n > 0 and cen_n > 0) else 0.48
        raw_15["market_evidence"] = (
            me_sc,
            f"Neutral contextual evidence (Census={cen_n:,}, MoC matching={moc_n:,}); capped <=0.58 because customer demand is unobserved.",
        )
    else:
        raw_15["market_evidence"] = (None, "Unavailable: location context not supplied.")

    # 10. operating_complexity
    cx_map = {"LOW": 0.90, "MEDIUM": 0.68, "HIGH": 0.42}
    cx_base = cx_map.get(opp["complexity"], 0.65)
    if exp_yrs is not None and exp_yrs >= 2.0 and opp["complexity"] == "HIGH":
        cx_base = 0.82
    raw_15["operating_complexity"] = (cx_base, f"Documented operating complexity is {opp['complexity']}.")

    # 11. equipment_availability (rewards verified suitable user-owned equipment & cost-saving premises!)
    eq_list = p.get("existing_equipment") or []
    has_res = bool(eq_list or p.get("premises") is not None or p.get("has_internet") or p.get("has_vehicle"))
    if has_res:
        parts: list[float] = []
        if p.get("premises") is not None:
            parts.append(0.92 if op_cfg["premises_effective"] in ("own", "home", "online") else 0.60)
        if eq_list or p.get("has_internet") or p.get("has_vehicle"):
            if eq_ded["deducted_items"]:
                parts.append(min(1.0, 0.80 + 0.10 * len(eq_ded["deducted_items"])))
            else:
                parts.append(0.32)
        eq_sc = round(sum(parts) / len(parts), 4)
        raw_15["equipment_availability"] = (
            eq_sc,
            (
                f"Verified owned equipment matched ({len(eq_ded['deducted_items'])} item(s), saving ${eq_ded['total_deduction_usd']:,.2f}); premises={p.get('premises') or 'unspecified'}."
                if eq_ded["deducted_items"]
                else f"Premises={p.get('premises') or 'unspecified'}; stated equipment does not directly offset mandatory equipment for this business."
            ),
        )
    else:
        raw_15["equipment_availability"] = (None, "Unavailable: existing equipment and premises not supplied.")

    # 12. financial_resilience
    res_signals: list[float] = []
    if p.get("emergency_reserve") is not None and budget_usd and budget_usd > 0:
        res_ratio = reserve_usd / budget_usd
        res_signals.append(0.92 if res_ratio >= 0.15 else (0.75 if res_ratio >= 0.05 else 0.50))
    if der["max_acceptable_loss_usd"] is not None and startup_req > 0:
        res_signals.append(0.92 if startup_req <= der["max_acceptable_loss_usd"] else max(0.20, 0.85 * (der["max_acceptable_loss_usd"] / startup_req)))
    if der["monthly_operating_budget_usd"] is not None:
        m_fix = fast_fin["monthly_fixed_expenses_usd"]
        res_signals.append(min(1.0, der["monthly_operating_budget_usd"] / m_fix) if m_fix > 0 else 0.95)
    if res_signals:
        raw_15["financial_resilience"] = (
            round(sum(res_signals) / len(res_signals), 4),
            f"Resilience across reserve protection, max-loss alignment, and monthly operating budget ({len(res_signals)} signal(s)).",
        )
    else:
        raw_15["financial_resilience"] = (None, "Unavailable: reserve, max loss, and monthly operating budget not explicitly supplied.")

    # 13. risk_compatibility
    rtol = p.get("risk_tolerance")
    if rtol:
        opp_risk_tier = "high" if opp["complexity"] == "HIGH" or total_req >= 6000 else ("low" if opp["complexity"] == "LOW" and total_req <= 2000 else "moderate")
        rt_table = {
            ("low", "low"): 0.95, ("low", "moderate"): 0.58, ("low", "high"): 0.22,
            ("moderate", "low"): 0.82, ("moderate", "moderate"): 0.90, ("moderate", "high"): 0.52,
            ("high", "low"): 0.68, ("high", "moderate"): 0.82, ("high", "high"): 0.86,
        }
        raw_15["risk_compatibility"] = (rt_table.get((rtol, opp_risk_tier), 0.65), f"User risk tolerance '{rtol}' vs business risk tier '{opp_risk_tier}'.")
    else:
        raw_15["risk_compatibility"] = (None, "Unavailable: risk tolerance not supplied.")

    # 14. business_model_preference
    if user_modes or p.get("operating_configuration"):
        opp_m = set(opp["supported_modes"])
        cfg_ok = p.get("operating_configuration") in opp.get("supported_operating_configurations", [])
        if (set(user_modes) & opp_m) or cfg_ok:
            bm_sc, bm_note = 0.96, f"Supports requested operating mode/configuration ({op_cfg['configuration']})."
        else:
            bm_sc, bm_note = 0.22, f"Operating mode mismatch (supports {opp['supported_modes']})."
        raw_15["business_model_preference"] = (bm_sc, bm_note)
    else:
        raw_15["business_model_preference"] = (None, "Unavailable: business mode preference not supplied.")

    # 15. growth_potential
    raw_15["growth_potential"] = (
        round(float(opp["growth_potential_index"]), 4),
        f"Qualitative scalability & digital readiness index ({opp['digital_readiness']} digital readiness; NOT a revenue forecast).",
    )

    # Aggregate ONLY available factors (zero score inflation for missing evidence!)
    avail_weight_sum = sum(w[k] for k, (val, _) in raw_15.items() if val is not None)
    weighted_coverage_pct = round(avail_weight_sum, 2)
    factor_contributions: dict[str, Any] = {}
    suitability_sum = 0.0
    for k, wk in w.items():
        val, detail = raw_15[k]
        if val is not None and avail_weight_sum > 0:
            eff_w = round((wk / avail_weight_sum) * 100.0, 2)
            pts = round(val * eff_w, 2)
            suitability_sum += pts
            factor_contributions[k] = {
                "available": True, "raw_score": val, "configured_weight": wk,
                "effective_weight_pct": eff_w, "contribution_points": pts, "detail": detail,
            }
        else:
            factor_contributions[k] = {
                "available": False, "raw_score": None, "configured_weight": wk,
                "effective_weight_pct": 0.0, "contribution_points": 0.0, "detail": detail,
            }

    suitability_score = round(min(100.0, max(0.0, suitability_sum)), 2)

    # Stage 7: Fast 12-Category Explainable Risk Assessment (reusing fast_fin without 4x12m overhead!)
    risk_res = assess_business_risks(
        business_id=opp["business_id"],
        profile=p,
        location_data=loc_data,
        fast_financial_metrics=fast_fin if avail_usd is not None else None,
    )

    # Phase 8: Claim-Level Evidence Verification
    claim_verif = build_and_verify_recommendation_claims(
        opp=opp,
        prof_wrap=prof_wrap,
        fin_data=fast_fin,
        loc_data=loc_data,
    )

    # Phase 13: Evidence Quality System
    ev_assess = _assess_evidence_quality_v75(
        opp=opp,
        prof_wrap=prof_wrap,
        weighted_coverage_pct=weighted_coverage_pct,
        loc_data=loc_data,
        claim_verification=claim_verif,
    )

    pos: list[str] = []
    neg: list[str] = []
    if elig_status == "ELIGIBLE":
        pos.append(
            f"Fits within available capital (${avail_usd:,.2f} available vs ${total_req:,.2f} modeled startup + working capital under '{op_cfg['configuration']}')."
        )
    if eq_ded["deducted_items"]:
        pos.append(
            f"Verified owned equipment reduces upfront cost by ${eq_ded['total_deduction_usd']:,.2f} ({', '.join(d['label'] for d in eq_ded['deducted_items'])})."
        )
    if factor_contributions["skill_compatibility"]["available"] and (factor_contributions["skill_compatibility"]["raw_score"] or 0) >= 0.70:
        pos.append(factor_contributions["skill_compatibility"]["detail"])
    if factor_contributions["personal_interest"]["available"] and (factor_contributions["personal_interest"]["raw_score"] or 0) >= 0.85:
        pos.append("Directly matches your stated business interests.")
    if op_cfg["premises_effective"] in ("home", "own", "online"):
        pos.append(f"Avoids monthly shopfront rent under '{op_cfg['configuration']}' setup.")
    if opp["time_requirements"]["part_time_feasible"]:
        pos.append("Can start lean or part-time while validating demand.")

    if hard_failures:
        neg.extend([f"Hard constraint failed: {hf}" for hf in hard_failures])
    if cond_notes:
        neg.extend(cond_notes)
    if fast_fin["conservative_operating_profit_usd"] <= 0:
        neg.append("Conservative (-25% sales) scenario turns operating profit negative — verify demand before committing.")
    if opp["competition_sensitivity"] == "HIGH":
        neg.append("High local competition sensitivity; differentiation is critical.")
    if not neg:
        neg.append(f"Financial costs are {opp['evidence_quality']} — real local supplier & rent quotes are still required.")

    missing_info = sorted(
        {k for k, v in factor_contributions.items() if not v["available"]}
        | set(ev_assess["missing_evidence"][:3])
    )
    improvement_actions = [
        f"Collect 3 local quotes for {opp['name_en']} equipment and inputs to replace {opp['evidence_quality']} ranges.",
        f"Validate willingness-to-pay with 10 target customers in {prov or 'your area'} before committing capital.",
        "Run the V7.5 What-If stress test (Sales -30%, Rent +20%) and generate a 30-day preparation plan.",
    ]

    fin_feas_status = (
        "UNVERIFIED_MISSING_BUDGET" if avail_usd is None
        else ("AFFORDABLE" if (fast_fin["funding_gap_usd"] or 0) == 0 else ("PARTIAL_STARTUP_ONLY" if avail_usd >= max(0.0, opp["startup_cost_range_usd"]["min"] - eq_ded["total_deduction_usd"]) else "UNAFFORDABLE"))
    )

    km = p.get("preferred_language") == "km"
    ded_note_en = f" (after ${eq_ded['total_deduction_usd']:,.2f} verified owned-equipment deduction)" if eq_ded["total_deduction_usd"] > 0 else ""
    ded_note_km = f" (ក្រោយដកឧបករណ៍មានស្រាប់ ${eq_ded['total_deduction_usd']:,.2f})" if eq_ded["total_deduction_usd"] > 0 else ""
    expl_en = (
        f"{opp['name_en']} ({opp['category']} · {op_cfg['configuration']}) is {elig_status} with a suitability score of "
        f"{suitability_score:.1f}/100 (NOT a probability of business success). Modeled required capital is "
        f"${total_req:,.2f}{ded_note_en} (${startup_req:,.2f} startup + ${wc_req:,.2f} working capital; {opp['evidence_quality']}). "
        f"Evidence quality: {ev_assess['level']} ({weighted_coverage_pct:.0f}% weighted factor coverage). "
        f"Business risk: {risk_res['business_risk_summary']['overall_level']} | Data uncertainty: {risk_res['data_uncertainty_summary']['overall_level']}."
    )
    expl_km = (
        f"{opp['name_km']} ({opp['name_en']}) មានស្ថានភាព {elig_status} ជាមួយពិន្ទុភាពសមស្រប {suitability_score:.1f}/100 "
        f"(មិនមែនជាប្រូបាប៊ីលីតេជោគជ័យ ឬចំណេញទេ)។ ដើមទុនសន្មតត្រូវការ ${total_req:,.2f}{ded_note_km} "
        f"(ទុនចាប់ផ្តើម ${startup_req:,.2f} + ទុនបង្វិល ${wc_req:,.2f})។ "
        f"កម្រិតភស្តុតាង៖ {ev_assess['level']} ({weighted_coverage_pct:.0f}%) · ហានិភ័យអាជីវកម្ម៖ {risk_res['business_risk_summary']['overall_level']}។"
    )

    return {
        "recommendation_id": uuid.uuid4().hex[:16],
        "business_id": opp["business_id"],
        "taxonomy_id": opp["taxonomy_id"],
        "business_name": opp["name_en"],
        "business_name_km": opp["name_km"],
        "category": opp["category"],
        "subcategory": opp["subcategory"],
        "business_model": opp["business_model"],
        "supported_modes": opp["supported_modes"],
        "operating_configuration": op_cfg["configuration"],
        "skill_domains": opp["skill_domains"],
        "eligibility_status": elig_status,
        "hard_constraint_failures": hard_failures,
        "conditional_requirements": cond_notes,
        "suitability_score": suitability_score,
        "suitability_is_probability": False,
        "suitability_disclaimer": "Explainable 15-factor fit score (0–100). NEVER a probability of business success or profitability.",
        "predicted_profitability": None,
        "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
        "evidence_coverage_pct": weighted_coverage_pct,
        "evidence_assessment": ev_assess,
        "claim_verification": claim_verif,
        "equipment_deduction": eq_ded,
        "financial_feasibility_status": fin_feas_status,
        "financial_feasibility": fast_fin,
        "cost_structure": opp["cost_structure"],
        "market_and_location": {
            "province": prov,
            "analysis_scope": loc_data["analysis_scope"] if loc_data else "UNSPECIFIED",
            "osm_province_peers": loc_data["observed_mapped_businesses_osm"]["province_same_category_pois"] if loc_data else None,
            "moc_matching_companies": loc_data["registered_companies_moc"]["matching_similar_count"] if loc_data else None,
            "census_2022_establishments": loc_data["estimated_geographic_context_census_2022"]["province_establishments_2022"] if loc_data else None,
            "competition_note": factor_contributions["competition_conditions"]["detail"],
            "location_evidence_coverage": loc_data["location_evidence_coverage"] if loc_data else "INSUFFICIENT",
        },
        "risk_assessment": {
            "business_risk_summary": risk_res["business_risk_summary"],
            "data_uncertainty_summary": risk_res["data_uncertainty_summary"],
            "top_risks": [r for r in risk_res["risks"] if r["level"] in ("HIGH", "MODERATE")][:4],
        },
        "factor_contributions": factor_contributions,
        "positive_factors": pos,
        "negative_factors": neg,
        "missing_information": missing_info,
        "explanation_en": expl_en,
        "explanation_km": expl_km,
        "explanation": expl_km if km else expl_en,
        "alternative_options": opp["possible_alternatives"],
        "improvement_actions": improvement_actions,
        "sources": opp["evidence_sources"],
    }


def _candidate_similarity(a: dict[str, Any], b: dict[str, Any]) -> float:
    """Explainable pairwise similarity in [0, 1] for MMR diversity-aware reranking."""
    same_cat = 1.0 if a["category"] == b["category"] else 0.0
    same_mod = 1.0 if a["business_model"] == b["business_model"] else 0.0
    dom_a = set(a.get("skill_domains") or [])
    dom_b = set(b.get("skill_domains") or [])
    dom_sim = (len(dom_a & dom_b) / len(dom_a | dom_b)) if (dom_a or dom_b) else 0.0
    return round(0.45 * same_cat + 0.30 * same_mod + 0.25 * dom_sim, 4)


def _select_top_n_mmr(candidates: list[dict[str, Any]], top_n: int, *, diversity_mode: str = "mmr") -> list[dict[str, Any]]:
    """Stage 8: Explainable Maximal Marginal Relevance (MMR) reranking with 0% duplicate business_id guarantee.

    Preserves hard eligibility & relevance (never picks low-relevance candidates solely for diversity).
    """
    ordered = sorted(
        candidates,
        key=lambda x: (-x["suitability_score"], x["financial_feasibility"]["total_required_capital_usd"], x["business_id"]),
    )
    if not ordered:
        return []
    if diversity_mode == "none":
        out = ordered[:top_n]
        for idx, item in enumerate(out, 1):
            item["rank"] = idx
            item["diversity_penalty_applied"] = 0.0
            item["mmr_score"] = round(item["suitability_score"] / 100.0, 4)
        return out

    lam = float(DIVERSITY_CFG.get("mmr_lambda", 0.78))
    selected: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    remaining = list(ordered)

    # First pick is strictly highest suitability score (never sacrifices #1 relevance!)
    first = remaining.pop(0)
    first["diversity_penalty_applied"] = 0.0
    first["mmr_score"] = round(first["suitability_score"] / 100.0, 4)
    seen_ids.add(first["business_id"])
    selected.append(first)

    top_suit = first["suitability_score"]
    while remaining and len(selected) < top_n:
        best_i = 0
        best_mmr = -1e9
        best_sim = 0.0
        for idx, cand in enumerate(remaining):
            if cand["business_id"] in seen_ids:
                continue
            rel = cand["suitability_score"] / 100.0
            max_sim = max(_candidate_similarity(cand, s) for s in selected)
            # Relevance floor guard: never leapfrog a candidate >10 suitability points behind Top-1 purely for diversity
            gap_guard = 0.20 if (top_suit - cand["suitability_score"]) > 10.0 else 0.0
            mmr = lam * rel - (1.0 - lam) * max_sim - gap_guard
            if mmr > best_mmr:
                best_mmr = mmr
                best_i = idx
                best_sim = max_sim
        pick = remaining.pop(best_i)
        if pick["business_id"] in seen_ids:
            continue
        pick["diversity_penalty_applied"] = round((1.0 - lam) * best_sim * 100.0, 2)
        pick["mmr_score"] = round(best_mmr, 4)
        seen_ids.add(pick["business_id"])
        selected.append(pick)

    for rank_i, item in enumerate(selected, 1):
        item["rank"] = rank_i
    return selected


def recommend_v75(
    *,
    profile: UserProfileV75 | dict[str, Any],
    top_n: int = 5,
    weights: dict[str, float] | None = None,
    include_rag_evidence: bool = True,
    diversity_mode: str = "mmr",
) -> dict[str, Any]:
    """Execute the full 10-Stage SmartRobor AI V7.5.1 Recommendation Pipeline."""
    t0 = time.perf_counter()
    if top_n not in (1, 2, 3, 5, 10):
        raise ValueError("top_n must be one of 1, 2, 3, 5, 10.")
    w = validate_v75_weights(weights)

    # Stage 1: User profile validation
    prof_wrap = validate_and_enrich_profile(profile)
    p = prof_wrap["profile"]
    der = prof_wrap["derived"]

    # Stage 2: Candidate business retrieval (52 documented Cambodian contexts)
    opps = build_v75_opportunities()
    loc_cache: dict[str, dict[str, Any]] = {}

    eligible_pool: list[dict[str, Any]] = []
    conditional_pool: list[dict[str, Any]] = []
    insufficient_pool: list[dict[str, Any]] = []
    ineligible_pool: list[dict[str, Any]] = []

    for opp in opps:
        ev = evaluate_single_candidate_v75(opp, prof_wrap, weights=w, location_cache=loc_cache)
        st = ev["eligibility_status"]
        if st == "ELIGIBLE":
            eligible_pool.append(ev)
        elif st == "CONDITIONALLY_ELIGIBLE":
            conditional_pool.append(ev)
        elif st == "INSUFFICIENT_INFORMATION":
            insufficient_pool.append(ev)
        else:
            ineligible_pool.append({
                "business_id": ev["business_id"],
                "business_name": ev["business_name"],
                "business_name_km": ev["business_name_km"],
                "category": ev["category"],
                "eligibility_status": "INELIGIBLE",
                "total_required_capital_usd": ev["financial_feasibility"]["total_required_capital_usd"],
                "funding_gap_usd": ev["financial_feasibility"]["funding_gap_usd"],
                "hard_constraint_failures": ev["hard_constraint_failures"],
            })

    # Stage 8: MMR Diversity-Aware Ranking (strictly ELIGIBLE only in `recommendations`)
    selected_eligible = _select_top_n_mmr(eligible_pool, top_n, diversity_mode=diversity_mode)
    selected_conditional = _select_top_n_mmr(conditional_pool, min(top_n, 5), diversity_mode=diversity_mode)
    selected_insufficient = (
        _select_top_n_mmr(insufficient_pool, top_n, diversity_mode=diversity_mode)
        if (not eligible_pool and der["available_capital_usd"] is None)
        else []
    )

    # Optional Stage 9 RAG evidence retrieval
    rag_citations: list[dict[str, Any]] = []
    if include_rag_evidence and (p.get("province") or p.get("skills") or p.get("preferred_categories")):
        try:
            q_parts = [p.get("province") or "Cambodia", *(p.get("skills") or [])[:2], *(p.get("preferred_categories") or [])[:2], "business"]
            rag_res = search_evidence_v73(
                EvidenceSearchRequestV66(query=" ".join(q_parts), mode="reranked", province=p.get("province"), k=3)
            )
            rag_citations = rag_res.get("items", [])
        except Exception:
            rag_citations = []

    # Stage 10: Final Factual, Financial & Claim-Level Validation Gate
    validation_errors: list[str] = []
    seen_ids = [r["business_id"] for r in selected_eligible]
    if len(seen_ids) != len(set(seen_ids)):
        validation_errors.append("duplicate_recommendation_detected")
    avail_usd = der["available_capital_usd"]
    for r in selected_eligible:
        if avail_usd is not None and r["financial_feasibility"]["total_required_capital_usd"] > avail_usd + 0.01:
            validation_errors.append(f"budget_violation:{r['business_id']}")
        if r["suitability_is_probability"] is not False or r["profitability_prediction_enabled"] is not False:
            validation_errors.append(f"probability_flag_violation:{r['business_id']}")
        if r["claim_verification"]["unsupported_claims"] > 0:
            validation_errors.append(f"unsupported_claim:{r['business_id']}")
    assert not validation_errors, f"Stage 10 validation gate failed: {validation_errors}"

    # Phase 4: Structured Recommendation Status & Intelligent Empty-Result Handling
    has_contradiction = bool(prof_wrap["contradictions"]) or (p.get("available_hours_per_week") == 0)
    if der["currency_clarification_required"] or avail_usd is None:
        rec_status = "CLARIFICATION_REQUIRED"
    elif has_contradiction and not selected_eligible:
        rec_status = "CONSTRAINT_CONFLICT"
    elif len(selected_eligible) >= top_n:
        rec_status = "RECOMMENDATIONS_AVAILABLE"
    elif 1 <= len(selected_eligible) < top_n:
        rec_status = "PARTIAL_RECOMMENDATIONS"
    elif selected_conditional or ineligible_pool:
        rec_status = "NO_AFFORDABLE_BUSINESS"
    else:
        rec_status = "INSUFFICIENT_EVIDENCE"

    # Phase 1 (V7.6 Issue A Fix): When eligible businesses already exist, overall min_additional_capital is 0.0
    # (never misleadingly showing $135 or $20 from conditional alternatives as if eligible options need more money!).
    # Specific conditional alternatives retain their own individual `funding_gap_usd`.
    if selected_eligible:
        min_additional_capital: float | None = 0.0
    elif rec_status in ("CLARIFICATION_REQUIRED", "CONSTRAINT_CONFLICT"):
        min_additional_capital = None
    else:
        gap_candidates = [
            float(c["financial_feasibility"]["funding_gap_usd"])
            for c in selected_conditional
            if c["financial_feasibility"]["funding_gap_usd"] is not None and c["financial_feasibility"]["funding_gap_usd"] > 0
        ]
        if not gap_candidates and avail_usd is not None and not has_contradiction:
            gap_candidates = [
                float(x["funding_gap_usd"])
                for x in ineligible_pool
                if x.get("funding_gap_usd") is not None and x["funding_gap_usd"] > 0
                and all("insufficient_available_capital" in hf for hf in x["hard_constraint_failures"])
            ]
        min_additional_capital = round(min(gap_candidates), 2) if gap_candidates else None

    # Clarification question & next actions (Khmer + English)
    clar_en = "Do you already own a laptop, smartphone, motorbike, or specific skills that could reduce startup costs?"
    clar_km = "តើអ្នកមានកុំព្យូទ័រ ទូរស័ព្ទ ម៉ូតូ ឬជំនាញអ្វីខ្លះ ដែលអាចប្រើសម្រាប់ចាប់ផ្តើមអាជីវកម្មបាន?"
    if prof_wrap["missing_high_impact_questions"]:
        q0 = prof_wrap["missing_high_impact_questions"][0]
        clar_en = q0["question_en"]
        clar_km = q0["question_km"]

    guidance_en: str | None = None
    guidance_km: str | None = None
    next_actions_en: list[str] = []
    next_actions_km: list[str] = []

    if rec_status == "CLARIFICATION_REQUIRED":
        if der["currency_clarification_required"]:
            guidance_en = f"Budget ({p['investment_budget']:,.2f}) was provided without currency. Please specify USD ($) or KHR (៛) to verify affordability."
            guidance_km = f"អ្នកបានបញ្ចូលដើមទុន ({p['investment_budget']:,.2f}) ដោយមិនទាន់បញ្ជាក់រូបិយប័ណ្ណ។ សូមបញ្ជាក់ USD ឬ KHR ដើម្បីផ្ទៀងផ្ទាត់ភាពសមស្រប។"
        else:
            guidance_en = "Please provide your available investment budget and currency so SmartRobor can verify hard financial eligibility."
            guidance_km = "សូមផ្តល់ដើមទុន និងរូបិយប័ណ្ណ ដើម្បីឱ្យ SmartRobor ផ្ទៀងផ្ទាត់លទ្ធភាពហិរញ្ញវត្ថុ។"
        next_actions_en = ["Confirm investment budget and currency (USD or KHR).", "Confirm your protected personal emergency reserve."]
        next_actions_km = ["បញ្ជាក់ដើមទុនសរុប និងរូបិយប័ណ្ណ (USD ឬ KHR)។", "បញ្ជាក់ប្រាក់បម្រុងគ្រាអាសន្នដែលត្រូវការពារ។"]
    elif rec_status == "CONSTRAINT_CONFLICT":
        guidance_en = (
            "No business qualifies because your active constraints conflict: "
            + "; ".join(prof_wrap["contradictions"] or ["0 available working hours/week"])
            + ". Adjust conflicting constraints (without reducing your emergency reserve) to see eligible options."
        )
        guidance_km = (
            "គ្មានអាជីវកម្មណាអាចជាប់លក្ខខណ្ឌបានទេ ដោយសារលក្ខខណ្ឌរបស់អ្នកមានការប៉ះទង្គិចគ្នា (ឧ. ម៉ោងធ្វើការ ០ ម៉ោង ឬប្រភេទចង់បានស្ទួននឹងប្រភេទដកចេញ)។ សូមកែសម្រួលលក្ខខណ្ឌជាមុនសិន។"
        )
        next_actions_en = ["Update weekly available hours (>0 hrs/wk) or remove contradictory category exclusions."]
        next_actions_km = ["កែសម្រួលម៉ោងធ្វើការប្រចាំសប្តាហ៍ ឬដកចេញលក្ខខណ្ឌដែលផ្ទុយគ្នា។"]
    elif rec_status == "NO_AFFORDABLE_BUSINESS":
        if avail_usd == 0:
            guidance_en = (
                "Available investment capital is $0 (your emergency reserve remains strictly protected). "
                "Not all businesses require zero cost — start with skills preparation, customer validation, and listing existing resources (phone, laptop, motorbike) before spending money."
            )
            guidance_km = (
                "ដើមទុនប្រើប្រាស់បានបច្ចុប្បន្នគឺ $0 (ប្រាក់បម្រុងគ្រាអាសន្នត្រូវបានការពារដាច់ដោយឡែក)។ "
                "មិនមែនអាជីវកម្មទាំងអស់សុទ្ធតែមិនប្រើទុនទេ — សូមចាប់ផ្តើមពីការរៀបចំជំនាញ ស្ទង់តម្រូវការអតិថិជន និងពិនិត្យឧបករណ៍មានស្រាប់ (ទូរស័ព្ទ កុំព្យូទ័រ ឬម៉ូតូ) ជាមុនសិន។"
            )
            next_actions_en = [
                "List existing skills and equipment you already own (smartphone, laptop, motorbike, kitchen).",
                "Interview 10 potential customers to validate demand before saving startup capital.",
                f"Save toward ~${min_additional_capital:,.2f} (plus emergency buffer) for an entry micro-service." if min_additional_capital else "Build a realistic savings plan before committing expenses.",
            ]
            next_actions_km = [
                "រាយបញ្ជីជំនាញ និងឧបករណ៍ដែលអ្នកមានស្រាប់ (ទូរស័ព្ទ កុំព្យូទ័រ ម៉ូតូ ឬផ្ទះបាយ)។",
                "សម្ភាសអតិថិជនគោលដៅ ១០ នាក់ដើម្បីផ្ទៀងផ្ទាត់តម្រូវការមុនពេលចំណាយទុន។",
                "រៀបចំផែនការសន្សំទុនជាក់ស្តែង ដោយមិនប៉ះពាល់ប្រាក់បម្រុងគ្រាអាសន្ន។",
            ]
        else:
            gap_txt = f" Minimum estimated additional capital for the nearest option is ~${min_additional_capital:,.2f}." if min_additional_capital else ""
            guidance_en = (
                f"No documented business fully covers both startup and working capital within ${avail_usd:,.2f} available capital and current filters.{gap_txt} "
                "Consider home-based/part-time configurations, listing equipment you already own, or reviewing conditional alternatives below."
            )
            guidance_km = (
                f"គ្មានអាជីវកម្មណាគ្របដណ្តប់ទាំងទុនចាប់ផ្តើម និងទុនបង្វិលក្នុងទុន ${avail_usd:,.2f} និងលក្ខខណ្ឌបច្ចុប្បន្នទេ។ "
                "អ្នកអាចពិចារណាចាប់ផ្តើមពីផ្ទះ ធ្វើក្រៅម៉ោង ប្រើឧបករណ៍មានស្រាប់ ឬពិនិត្យជម្រើសមានលក្ខខណ្ឌខាងក្រោម។"
            )
            next_actions_en = [
                "List existing equipment (laptop, smartphone, motorbike, kitchen, land) to deduct verified upfront costs.",
                "Switch to a start-from-home, online-only, or part-time operating configuration.",
                "Review conditional alternatives and verify real local prices before committing.",
            ]
            next_actions_km = [
                "បញ្ចូលឧបករណ៍ដែលមានស្រាប់ (កុំព្យូទ័រ ទូរស័ព្ទ ម៉ូតូ ផ្ទះបាយ ឬដី) ដើម្បីកាត់បន្ថយចំណាយដំបូង។",
                "ពិចារណាចាប់ផ្តើមពីផ្ទះ អនឡាញ ឬក្រៅម៉ោងដើម្បីកាត់បន្ថយថ្លៃជួល។",
                "ពិនិត្យជម្រើសមានលក្ខខណ្ឌ និងផ្ទៀងផ្ទាត់តម្លៃទីផ្សារជាក់ស្តែង។",
            ]
    elif rec_status == "PARTIAL_RECOMMENDATIONS":
        guidance_en = f"Returned {len(selected_eligible)} eligible option(s) out of {top_n} requested under your budget (${avail_usd:,.2f}) and constraints."
        guidance_km = f"រកឃើញអាជីវកម្មសមស្របតាមលក្ខខណ្ឌចំនួន {len(selected_eligible)} ក្នុងចំណោម {top_n} ដែលបានស្នើសុំ។"

    empty_result_guidance = {
        "status": rec_status,
        "reason_en": guidance_en,
        "reason_km": guidance_km,
        "available_capital_usd": avail_usd,
        "emergency_reserve_protected_usd": der["emergency_reserve_usd"],
        "active_constraints": {
            "province": p.get("province"),
            "business_modes": p.get("business_modes"),
            "excluded_categories": p.get("excluded_categories"),
            "available_hours_per_week": p.get("available_hours_per_week"),
            "premises": p.get("premises"),
            "contradictions": prof_wrap["contradictions"],
        },
        "missing_information": [q["field"] for q in prof_wrap["missing_high_impact_questions"]],
        "conditional_alternatives": [
            {
                "business_id": c["business_id"],
                "business_name": c["business_name"],
                "business_name_km": c["business_name_km"],
                "eligibility_status": "CONDITIONALLY_ELIGIBLE",
                "total_required_capital_usd": c["financial_feasibility"]["total_required_capital_usd"],
                "funding_gap_usd": c["financial_feasibility"]["funding_gap_usd"],
                "conditions": c["conditional_requirements"],
            }
            for c in selected_conditional
        ],
        "min_additional_capital_usd": min_additional_capital,
        "existing_resources_savings_hint": (
            "Owning a laptop ($220–$380), smartphone ($120–$180), kitchen cookware ($90–$160), "
            "sewing machine ($170), or home premises (eliminates rent) can materially lower startup cost."
        ),
        "suggested_next_actions_en": next_actions_en,
        "suggested_next_actions_km": next_actions_km,
        "clarification_question_en": clar_en,
        "clarification_question_km": clar_km,
        "safety_guarantees": {
            "emergency_reserve_reduced": False,
            "budget_inflated": False,
            "conditional_promoted_to_eligible": False,
            "borrowing_recommended_automatically": False,
        },
    }

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "version": VERSION,
        "engine": ENGINE_NAME,
        "recommendation_status": rec_status,
        "diversity_mode": diversity_mode,
        "scoring_paradigm": V75_CFG["scoring_paradigm"],
        "profitability_prediction_enabled": PROFITABILITY_PREDICTION_ENABLED,
        "latency_ms": latency_ms,
        "pipeline_stages": [
            "1_profile_validation",
            "2_candidate_retrieval",
            "3_hard_eligibility_constraints",
            "4_personalized_15_factor_scoring",
            "5_market_and_geographic_evidence",
            "6_financial_feasibility_decimal",
            "7_explainable_12_category_risk",
            "8_mmr_diversity_ranking",
            "9_explanation_and_claim_level_evidence",
            "10_factual_and_financial_validation_passed",
        ],
        "stage_10_validation": {
            "passed": True,
            "duplicate_rate": 0.0 if selected_eligible else None,
            "budget_constraint_compliance": 1.0 if selected_eligible else None,
            "hard_constraint_compliance": 1.0,
            "claim_level_evidence_verified": True,
            "unsupported_probability_claims": 0,
        },
        "profile_validation": prof_wrap,
        "requested_count": top_n,
        "eligible_count": len(eligible_pool),
        "conditional_count": len(conditional_pool),
        "insufficient_info_count": len(insufficient_pool),
        "ineligible_count": len(ineligible_pool),
        "returned_count": len(selected_eligible),
        "distinct_sectors_returned": len({r["category"] for r in selected_eligible}),
        "distinct_models_returned": len({r["business_model"] for r in selected_eligible}),
        "weights_15": w,
        "recommendations": selected_eligible,
        "conditional_options": selected_conditional,
        "preliminary_options": selected_insufficient,
        "ineligible_options": ineligible_pool,
        "empty_result_guidance": empty_result_guidance,
        "guidance_en": guidance_en,
        "guidance_km": guidance_km,
        "rag_evidence": rag_citations,
        "catalog_summary": catalog_v75_summary(),
        "disclaimer": (
            "Recommendations use deterministic multi-factor scoring over simulated/illustrative assumptions "
            "and public Cambodian records (OSM, MoC, Economic Census 2022). Suitability scores are NOT probabilities of business success or profit."
        ),
    }


def run_weight_sensitivity_analysis(
    profile: UserProfileV75 | dict[str, Any],
    *,
    perturbation_pct: float = 0.20,
    top_n: int = 5,
) -> dict[str, Any]:
    """Phase 5: Sensitivity analysis perturbing major scoring weights by +/-20% and checking ranking stability."""
    base_res = recommend_v75(profile=profile, top_n=top_n, include_rag_evidence=False)
    base_ids = [r["business_id"] for r in base_res["recommendations"]]
    base_set = set(base_ids)
    key_factors = [
        "budget_compatibility",
        "skill_compatibility",
        "personal_interest",
        "location_suitability",
        "risk_compatibility",
        "working_capital_adequacy",
    ]
    experiments: list[dict[str, Any]] = []
    for fk in key_factors:
        for direction, mult in (("plus_20pct", 1.0 + perturbation_pct), ("minus_20pct", 1.0 - perturbation_pct)):
            w_mod = dict(DEFAULT_WEIGHTS_15)
            new_val = round(w_mod[fk] * mult, 4)
            delta = new_val - w_mod[fk]
            other_keys = [k for k in w_mod if k != fk]
            other_sum = sum(w_mod[k] for k in other_keys)
            w_mod[fk] = new_val
            for ok in other_keys:
                w_mod[ok] = round(w_mod[ok] - delta * (w_mod[ok] / other_sum), 6)
            residual = round(100.0 - sum(w_mod.values()), 6)
            w_mod[other_keys[0]] = round(w_mod[other_keys[0]] + residual, 6)

            mod_res = recommend_v75(profile=profile, top_n=top_n, weights=w_mod, include_rag_evidence=False)
            mod_ids = [r["business_id"] for r in mod_res["recommendations"]]
            union_n = len(base_set | set(mod_ids))
            jaccard = round(len(base_set & set(mod_ids)) / union_n, 4) if union_n else 1.0
            top1_same = (base_ids[:1] == mod_ids[:1])
            experiments.append({
                "factor": fk,
                "perturbation": direction,
                "modified_weight": round(new_val, 2),
                "top_ids": mod_ids,
                "top_n_jaccard_overlap": jaccard,
                "top_1_unchanged": top1_same,
                "exact_order_unchanged": base_ids == mod_ids,
            })

    avg_jaccard = round(sum(e["top_n_jaccard_overlap"] for e in experiments) / len(experiments), 4) if experiments else 1.0
    top1_stability = round(sum(1 for e in experiments if e["top_1_unchanged"]) / len(experiments), 4) if experiments else 1.0
    return {
        "baseline_top_ids": base_ids,
        "perturbation_pct": perturbation_pct,
        "mean_top_n_jaccard_stability": avg_jaccard,
        "top_1_stability_rate": top1_stability,
        "experiments": experiments,
    }
