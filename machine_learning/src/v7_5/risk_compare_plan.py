"""Phases 9, 10 & 11: Explainable 12-Category Risk Assessment, 2–5 Business Comparison & Personalized 30-Day Action Plan.

Guarantees:
- Phase 9: Evaluates all 12 risk categories with transparent levels (LOW, MODERATE, HIGH, INSUFFICIENT_EVIDENCE),
  explicitly separating BUSINESS_RISK vs DATA_UNCERTAINTY, and never computing unsupported failure probabilities.
- Phase 10: Compares 2 to 5 businesses across 14 criteria without declaring one universally best.
- Phase 11: Generates tailored 4-week (30-day) business-specific preparation roadmaps integrated with V7 planning/exports
  (BMC, SWOT, PDF, DOCX, XLSX) and never initiates real-world purchases or transactions.
"""

from __future__ import annotations

from typing import Any

from src.v7_5.catalog import get_opportunity_by_id
from src.v7_5.financial_scenarios import compute_v75_financial_scenarios
from src.v7_5.location_market import analyze_location_market
from src.v7_5.profiling import UserProfileV75, validate_and_enrich_profile

RISK_CATEGORIES_12: tuple[str, ...] = (
    "capital_risk",
    "cash_flow_risk",
    "competition_risk",
    "location_uncertainty",
    "skill_mismatch",
    "operational_complexity",
    "supplier_dependency",
    "inventory_risk",
    "seasonality",
    "customer_concentration",
    "evidence_limitations",
    "regulatory_uncertainty",
)


def _risk_item(
    *,
    category: str,
    level: str,
    risk_type: str,
    description: str,
    supporting_evidence: str,
    potential_impact: str,
    suggested_mitigation: str,
    missing_information: str,
    uncertainty_explanation: str,
) -> dict[str, Any]:
    return {
        "category": category,
        "level": level,
        "risk_type": risk_type,  # BUSINESS_RISK or DATA_UNCERTAINTY
        "description": description,
        "supporting_evidence": supporting_evidence,
        "potential_impact": potential_impact,
        "suggested_mitigation": suggested_mitigation,
        "missing_information": missing_information,
        "uncertainty_explanation": uncertainty_explanation,
    }


def assess_business_risks(
    *,
    business_id: str,
    profile: UserProfileV75 | dict[str, Any] | None = None,
    location_data: dict[str, Any] | None = None,
    financial_data: dict[str, Any] | None = None,
    fast_financial_metrics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Phase 9: Explainable 12-category risk assessment distinguishing business risk from data uncertainty."""
    opp = get_opportunity_by_id(business_id)
    if not opp:
        raise ValueError(f"Unknown business_id '{business_id}'.")

    prof_wrap = validate_and_enrich_profile(profile or {})
    p = prof_wrap["profile"]
    der = prof_wrap["derived"]
    avail_usd = der["available_capital_usd"]
    reserve_usd = der["emergency_reserve_usd"]

    fin = financial_data
    if fin is None and fast_financial_metrics is None and der["investment_budget_usd"] is not None:
        fin = compute_v75_financial_scenarios(
            business_id=opp["business_id"],
            investment_budget=der["investment_budget_usd"],
            emergency_reserve=reserve_usd or 0.0,
            premises=p.get("premises") or ("home" if "home_based" in opp["supported_modes"] and "physical" not in opp["supported_modes"] else "rent"),
            currency="USD",
        )

    loc = location_data
    if loc is None and p.get("province"):
        loc = analyze_location_market(
            province=p.get("province"),
            district=p.get("district"),
            latitude=p.get("latitude"),
            longitude=p.get("longitude"),
            business_id=opp["business_id"],
        )

    items: list[dict[str, Any]] = []
    has_fin = (fin is not None) or (fast_financial_metrics is not None)

    # 1. Capital risk
    if avail_usd is None or not has_fin:
        items.append(_risk_item(
            category="capital_risk", level="INSUFFICIENT_EVIDENCE", risk_type="DATA_UNCERTAINTY",
            description="Cannot evaluate capital adequacy because investment budget or currency is missing.",
            supporting_evidence="Investment budget or currency not supplied.",
            potential_impact="Underfunded launch could stall before first revenue.",
            suggested_mitigation="Confirm total budget, currency, and protected emergency reserve before proceeding.",
            missing_information="Total investment budget, currency, and emergency reserve.",
            uncertainty_explanation="Capital risk cannot be scored without verified budget inputs.",
        ))
    else:
        if fast_financial_metrics is not None:
            req_cap = float(fast_financial_metrics["total_required_capital_usd"])
            gap = float(fast_financial_metrics["funding_gap_usd"] or 0.0)
        else:
            req_cap = fin["capital_breakdown"]["total_required_capital"]["amount"]
            gap = fin["capital_breakdown"]["funding_gap"]["amount"]
        ratio = avail_usd / req_cap if req_cap > 0 else 1.0
        lvl = "HIGH" if gap > 0 else ("MODERATE" if ratio < 1.25 else "LOW")
        items.append(_risk_item(
            category="capital_risk", level=lvl, risk_type="BUSINESS_RISK",
            description=(
                f"Funding gap of ${gap:,.2f} against modeled required capital of ${req_cap:,.2f}."
                if gap > 0
                else f"Available capital (${avail_usd:,.2f}) covers modeled requirement (${req_cap:,.2f}) with ${avail_usd - req_cap:,.2f} spare."
            ),
            supporting_evidence=f"Available=${avail_usd:,.2f}, Required=${req_cap:,.2f} ({opp['evidence_quality']}).",
            potential_impact="Insufficient capital forces borrowing or premature closure if launch costs run 15–25% over estimate.",
            suggested_mitigation="Start lean (smaller equipment/stock), protect personal reserve, or validate local vendor quotes first.",
            missing_information="Verified local supplier quotes for equipment and initial inventory.",
            uncertainty_explanation=f"Required capital relies on {opp['evidence_quality']} cost ranges rather than verified local quotes.",
        ))

    # 2. Cash flow risk
    if not has_fin:
        items.append(_risk_item(
            category="cash_flow_risk", level="INSUFFICIENT_EVIDENCE", risk_type="DATA_UNCERTAINTY",
            description="Cash flow resilience cannot be evaluated without budget and operating assumptions.",
            supporting_evidence="Financial scenario not computed.",
            potential_impact="Operating expenses may outpace early-month revenue.",
            suggested_mitigation="Run Conservative (-25% sales) scenario before committing to monthly fixed costs.",
            missing_information="Monthly fixed cost quotes and realistic early sales volume.",
            uncertainty_explanation="Early customer ramp-up speed is unknown.",
        ))
    else:
        if fast_financial_metrics is not None:
            cons_op = float(fast_financial_metrics["conservative_operating_profit_usd"])
            runway = fast_financial_metrics["cash_runway_months"]
            m_fix_amt = float(fast_financial_metrics["monthly_fixed_expenses_usd"])
        else:
            cons_op = fin["scenarios"]["conservative"]["net_operating_profit"]["amount"]
            runway = fin["scenarios"]["base"]["zero_revenue_cash_runway_months"]
            m_fix_amt = fin["scenarios"]["base"]["monthly_fixed_costs"]["amount"]
        lvl = "HIGH" if (cons_op < 0 or (runway is not None and runway < 2.0)) else ("MODERATE" if (runway is not None and runway < 4.0) else "LOW")
        items.append(_risk_item(
            category="cash_flow_risk", level=lvl, risk_type="BUSINESS_RISK",
            description=f"Conservative (-25% sales) operating profit is ${cons_op:,.2f}/mo; zero-revenue runway is {runway} months.",
            supporting_evidence=f"Monthly fixed costs=${m_fix_amt:,.2f}, runway={runway}m.",
            potential_impact="Slow early customer acquisition or seasonal dips could exhaust operating cash.",
            suggested_mitigation="Maintain at least 3 months of fixed costs as working capital and keep lease commitments short.",
            missing_information="Actual monthly customer acquisition rate during Months 1–3.",
            uncertainty_explanation="Unit sales and ramp-up curve are illustrative assumptions, not observed sales.",
        ))

    # 3. Competition risk
    if loc is None:
        items.append(_risk_item(
            category="competition_risk", level="INSUFFICIENT_EVIDENCE", risk_type="DATA_UNCERTAINTY",
            description="Competition level cannot be evaluated without a target province or GPS location.",
            supporting_evidence="No location supplied.",
            potential_impact="Entering an oversaturated micro-street compresses margins.",
            suggested_mitigation="Provide your province and GPS coordinates, and count direct competitors within 500m on foot.",
            missing_information="Target province, street address, and on-site competitor count.",
            uncertainty_explanation="OSM/MoC spatial context requires at least a province.",
        ))
    else:
        gps_a = loc["observed_mapped_businesses_osm"]["gps_radius_analysis"]
        prov_peers = loc["observed_mapped_businesses_osm"]["province_same_category_pois"] or 0
        comp_sens = opp["competition_sensitivity"]
        if gps_a is not None:
            near_c = gps_a["nearby_competitors_osm"]
            if gps_a["nearby_total_mapped_pois_osm"] == 0:
                lvl = "INSUFFICIENT_EVIDENCE"
                rtype = "DATA_UNCERTAINTY"
                desc = "Zero OSM records mapped near these coordinates — unmapped local competitors may still exist."
            elif near_c >= 12 or (near_c >= 6 and comp_sens == "HIGH"):
                lvl, rtype = "HIGH", "BUSINESS_RISK"
                desc = f"{near_c} mapped OSM peers within {gps_a['selected_radius_m']}m in a {comp_sens.lower()}-sensitivity sector."
            elif near_c >= 3:
                lvl, rtype = "MODERATE", "BUSINESS_RISK"
                desc = f"{near_c} mapped OSM peers within {gps_a['selected_radius_m']}m."
            else:
                lvl, rtype = "MODERATE", "DATA_UNCERTAINTY"
                desc = f"Only {near_c} mapped OSM peers within {gps_a['selected_radius_m']}m; verify unmapped informal competitors in person."
        else:
            lvl = "HIGH" if (prov_peers >= 80 and comp_sens == "HIGH") else "MODERATE"
            rtype = "BUSINESS_RISK" if prov_peers >= 15 else "DATA_UNCERTAINTY"
            desc = f"Province-level count shows {prov_peers} mapped OSM peers ({comp_sens} competition sensitivity)."
        items.append(_risk_item(
            category="competition_risk", level=lvl, risk_type=rtype,
            description=desc,
            supporting_evidence=f"OSM province peers={prov_peers}; MoC matching firms={loc['registered_companies_moc']['matching_similar_count']}.",
            potential_impact="Price wars and customer splitting reduce daily volume.",
            suggested_mitigation="Visit 5 nearby competitors to audit their pricing, quality, peak hours, and unmet customer needs.",
            missing_information="Unmapped informal street stalls and competitor pricing/quality.",
            uncertainty_explanation="OSM crowdsourced data is incomplete outside central urban zones; MoC lacks GPS.",
        ))

    # 4. Location uncertainty
    has_gps = p.get("latitude") is not None and p.get("longitude") is not None
    has_prov = bool(p.get("province"))
    loc_lvl = "LOW" if (has_gps and loc and loc["location_evidence_coverage"] == "MODERATE") else ("MODERATE" if has_prov else "HIGH")
    items.append(_risk_item(
        category="location_uncertainty", level=loc_lvl, risk_type="DATA_UNCERTAINTY",
        description=(
            "Micro-location coordinates supplied, though street foot traffic and local rent remain unmeasured."
            if has_gps else ("Province-level location only; exact neighborhood/street viability is unverified." if has_prov else "No target location specified.")
        ),
        supporting_evidence=f"Province={p.get('province') or 'None'}, GPS={'Provided' if has_gps else 'Not provided'}.",
        potential_impact="Poor site visibility or excessive rent can undermine an otherwise sound concept.",
        suggested_mitigation="Count actual foot traffic at morning, lunch, and evening peaks before signing any lease.",
        missing_information="Exact street frontage, foot traffic counts, parking access, and landlord lease terms.",
        uncertainty_explanation="Public datasets do not contain street-level foot traffic, rent, or household income.",
    ))

    # 5. Skill mismatch
    user_doms = set(der["skill_domains"])
    user_toks = set(der["skill_tokens"])
    req_doms = set(opp["skill_domains"])
    mand = set(opp["mandatory_skills"])
    lacked = {x.lower() for x in p.get("lacked_skills", [])}
    if not user_doms and not user_toks and not lacked:
        sk_lvl, sk_type = "INSUFFICIENT_EVIDENCE", "DATA_UNCERTAINTY"
        sk_desc = f"User skills were not provided; key skills for {opp['name_en']} are {', '.join(opp['required_skills'])}."
    elif (mand & lacked) or (mand and not (mand & (user_doms | user_toks))):
        sk_lvl, sk_type = "HIGH", "BUSINESS_RISK"
        sk_desc = f"Missing core mandatory skill domain(s): {', '.join(sorted(mand))}."
    elif user_doms & req_doms:
        sk_lvl, sk_type = "LOW", "BUSINESS_RISK"
        sk_desc = f"User skill domains ({', '.join(sorted(user_doms & req_doms))}) align with {opp['name_en']}."
    else:
        sk_lvl, sk_type = "MODERATE", "BUSINESS_RISK"
        sk_desc = f"Limited direct overlap between stated skills and required skills ({', '.join(opp['required_skills'])})."
    items.append(_risk_item(
        category="skill_mismatch", level=sk_lvl, risk_type=sk_type,
        description=sk_desc,
        supporting_evidence=f"User skill domains={sorted(user_doms) or ['none']}; required={opp['required_skills']}.",
        potential_impact="Quality errors, slow service, or dependence on costly hired specialists.",
        suggested_mitigation="Complete short hands-on training, apprentice locally, or partner with a skilled co-founder before investing.",
        missing_information="Verified practical proficiency or certifications.",
        uncertainty_explanation="Self-reported skill labels do not measure execution quality.",
    ))

    # 6. Operational complexity
    cx = opp["complexity"]
    exp = p.get("business_experience_years")
    cx_lvl = "HIGH" if (cx == "HIGH" and (exp is None or exp < 1.5)) else ("MODERATE" if cx in ("MEDIUM", "HIGH") else "LOW")
    items.append(_risk_item(
        category="operational_complexity", level=cx_lvl, risk_type="BUSINESS_RISK",
        description=f"{opp['name_en']} has {cx} operational complexity (recommended experience: {opp['recommended_experience_years']:g} yrs).",
        supporting_evidence=f"Catalog complexity={cx}, user experience={exp if exp is not None else 'unknown'} yrs.",
        potential_impact="Managing staff, daily schedules, inventory, and quality simultaneously can overwhelm first-time owners.",
        suggested_mitigation="Start with a simplified menu/service scope and standardize daily opening/closing checklists.",
        missing_information="Prior hands-on operational management experience." if exp is None else "Team size and delegation plan.",
        uncertainty_explanation="Execution complexity depends heavily on business scale and team reliability.",
    ))

    # 7. Supplier dependency
    sup_lvl = "HIGH" if opp["category"] in ("Food and beverage", "Agriculture") or opp["business_id"] in ("pharmacy", "clinic", "phone_repair_service") else "MODERATE"
    items.append(_risk_item(
        category="supplier_dependency", level=sup_lvl, risk_type="BUSINESS_RISK",
        description=f"Depends on reliable sourcing from: {', '.join(opp['supplier_requirements'][:2])}.",
        supporting_evidence=f"Catalog supplier chain: {len(opp['supplier_requirements'])} primary vendor groups.",
        potential_impact="Input price spikes, stockouts, or counterfeit parts directly disrupt daily revenue.",
        suggested_mitigation="Identify at least 2–3 backup suppliers and compare wholesale pricing/terms in Week 2.",
        missing_information="Confirmed wholesale quotes, minimum order quantities, and delivery lead times.",
        uncertainty_explanation="MoC directory lists registered firms but does not verify active wholesale supply terms.",
    ))

    # 8. Inventory risk
    inv_lvl = (
        "HIGH" if opp["category"] in ("Food and beverage", "Agriculture") or opp["business_id"] in ("clothes", "online_clothing_shop", "supermarket", "pharmacy")
        else ("LOW" if opp["business_model"] in ("Service", "Subscription") else "MODERATE")
    )
    items.append(_risk_item(
        category="inventory_risk", level=inv_lvl, risk_type="BUSINESS_RISK",
        description=(
            "Perishable goods or fast-changing seasonal inventory can cause spoilage or dead stock."
            if inv_lvl == "HIGH"
            else ("Service-led model keeps inventory exposure relatively low." if inv_lvl == "LOW" else "Moderate spare parts or consumable stock management required.")
        ),
        supporting_evidence=f"Business model={opp['business_model']}, category={opp['category']}.",
        potential_impact="Unsold or expired inventory locks up working capital and reduces realized gross margin.",
        suggested_mitigation="Use small frequent replenishment batches or pre-order models during the first 60 days.",
        missing_information="Actual supplier minimum order sizes and local spoilage rate.",
        uncertainty_explanation="Inventory turnover depends on actual daily customer demand.",
    ))

    # 9. Seasonality
    seas_lvl = (
        "HIGH" if opp["category"] == "Agriculture" or opp["business_id"] in ("hotel", "guest_house", "bar", "mobile_coffee_cart", "printing_photocopy_shop")
        else "MODERATE"
    )
    items.append(_risk_item(
        category="seasonality", level=seas_lvl, risk_type="BUSINESS_RISK",
        description=opp["seasonality_considerations"],
        supporting_evidence="Cambodia wet season (May–Oct) vs dry/festival peak season (Nov–Apr) domain context.",
        potential_impact="Revenue dips during monsoon or off-peak months can cause temporary cash deficits.",
        suggested_mitigation="Retain surplus cash from peak months to cover low-season fixed expenses.",
        missing_information="Monthly historical revenue curve for this specific neighborhood.",
        uncertainty_explanation="Provincial climate/holiday patterns are qualitative rather than localized sales series.",
    ))

    # 10. Customer concentration
    cc_lvl = "HIGH" if opp["business_id"] in ("it_support_service", "digital_marketing", "agri_product_trading") else "MODERATE"
    items.append(_risk_item(
        category="customer_concentration", level=cc_lvl, risk_type="BUSINESS_RISK",
        description=(
            "B2B / retainer or wholesale models can depend heavily on a small number of anchor clients."
            if cc_lvl == "HIGH"
            else f"Targets {', '.join(opp['target_customers'][:2])}; losing a key foot-traffic anchor (e.g., nearby school/office) affects sales."
        ),
        supporting_evidence=f"Target customer segments: {', '.join(opp['target_customers'])}.",
        potential_impact="Loss of 1–2 major buyers or shift in local commuter habits sharply reduces cash inflows.",
        suggested_mitigation="Diversify across walk-in, repeat community, and online/delivery channels.",
        missing_information="Validated willingness-to-pay interviews from target customers.",
        uncertainty_explanation="Customer acquisition and retention rates are not directly observable before launch.",
    ))

    # 11. Evidence limitations
    items.append(_risk_item(
        category="evidence_limitations", level="HIGH", risk_type="DATA_UNCERTAINTY",
        description=f"Financial cost figures are {opp['evidence_quality']} (0 independently verified field cost templates), and customer demand is unobserved.",
        supporting_evidence=f"Catalog evidence_quality={opp['evidence_quality']}; startup profitability ML prediction is DISABLED.",
        potential_impact="Relying on unverified assumptions without local price checks leads to inaccurate financial expectations.",
        suggested_mitigation="Replace every simulated assumption with 3 real local vendor/landlord quotes in Week 1–2.",
        missing_information="Verified local startup quotes, actual neighborhood demand, and competitor revenues.",
        uncertainty_explanation="This is a fundamental data limitation of current open Cambodian datasets, distinct from inherent business risk.",
    ))

    # 12. Regulatory uncertainty
    reg_lvl = "HIGH" if opp["business_id"] in ("pharmacy", "clinic", "bar", "restaurant", "hotel") else "MODERATE"
    items.append(_risk_item(
        category="regulatory_uncertainty", level=reg_lvl, risk_type="DATA_UNCERTAINTY",
        description=(
            "Requires sector-specific ministry licensing (e.g., Ministry of Health, Tourism, or food hygiene permits) in addition to business registration."
            if reg_lvl == "HIGH"
            else "Requires confirming local sangkat/municipal permits, MoC/GDT patent tax applicability, and signage rules."
        ),
        supporting_evidence=f"Sector={opp['category']}, business={opp['name_en']}.",
        potential_impact="Unexpected licensing delays, fines, or forced relocation.",
        suggested_mitigation="Confirm current registration and permit requirements with local authorities or a qualified advisor before paying deposits.",
        missing_information="Up-to-date municipal fee schedules and sector-specific permit eligibility.",
        uncertainty_explanation="SmartRobor does not provide legal or tax advice and does not track real-time regulatory fee updates.",
    ))

    biz_risks = [x for x in items if x["risk_type"] == "BUSINESS_RISK"]
    data_unc = [x for x in items if x["risk_type"] == "DATA_UNCERTAINTY"]
    high_biz = sum(1 for x in biz_risks if x["level"] == "HIGH")
    mod_biz = sum(1 for x in biz_risks if x["level"] == "MODERATE")
    overall_biz = "HIGH" if high_biz >= 3 else ("MODERATE" if (high_biz >= 1 or mod_biz >= 4) else "LOW")
    high_unc = sum(1 for x in data_unc if x["level"] in ("HIGH", "INSUFFICIENT_EVIDENCE"))
    overall_unc = "HIGH" if high_unc >= 2 else ("MODERATE" if high_unc >= 1 else "LOW")

    return {
        "engine": "7.5",
        "business_id": opp["business_id"],
        "business_name": opp["name_en"],
        "business_name_km": opp["name_km"],
        "total_categories_evaluated": len(items),
        "business_risk_summary": {
            "overall_level": overall_biz,
            "high_count": high_biz,
            "moderate_count": mod_biz,
            "low_count": sum(1 for x in biz_risks if x["level"] == "LOW"),
            "note": "Reflects operational, financial, and market risks based on supplied inputs and documented business characteristics.",
        },
        "data_uncertainty_summary": {
            "overall_level": overall_unc,
            "high_or_insufficient_count": high_unc,
            "note": "Reflects missing user inputs and public-data limitations — kept strictly separate from inherent business risk.",
        },
        "failure_probability_computed": False,
        "disclaimer": "Risk levels are explainable decision-support flags — NEVER statistical failure or bankruptcy probabilities.",
        "risks": items,
    }


def compare_businesses_v75(
    *,
    business_ids: list[str],
    profile: UserProfileV75 | dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Phase 10: Compare 2 to 5 business opportunities transparently across 14 criteria without declaring one universally best."""
    dedup_ids: list[str] = []
    for bid in business_ids:
        b = bid.strip()
        if b and b not in dedup_ids:
            dedup_ids.append(b)
    if not (2 <= len(dedup_ids) <= 5):
        raise ValueError(f"Comparison requires between 2 and 5 distinct business IDs (got {len(dedup_ids)}).")

    from src.v7_5.engine import evaluate_single_candidate_v75

    prof_wrap = validate_and_enrich_profile(profile or {})
    entries: list[dict[str, Any]] = []
    for bid in dedup_ids:
        opp = get_opportunity_by_id(bid)
        if not opp:
            raise ValueError(f"Unknown business_id '{bid}'.")
        ev = evaluate_single_candidate_v75(opp, prof_wrap)
        entries.append({
            "business_id": opp["business_id"],
            "business_name": opp["name_en"],
            "business_name_km": opp["name_km"],
            "category": opp["category"],
            "business_model": opp["business_model"],
            "eligibility_status": ev["eligibility_status"],
            "suitability_score": ev["suitability_score"],
            "evidence_level": ev["evidence_assessment"]["level"],
            "evidence_coverage_pct": ev["evidence_coverage_pct"],
            "initial_capital_usd": ev["financial_feasibility"]["startup_cost_usd"],
            "working_capital_usd": ev["financial_feasibility"]["working_capital_usd"],
            "total_required_capital_usd": ev["financial_feasibility"]["total_required_capital_usd"],
            "monthly_expenses_usd": ev["financial_feasibility"]["monthly_fixed_expenses_usd"],
            "skills_required": opp["required_skills"],
            "skill_score": ev["factor_contributions"]["skill_compatibility"]["raw_score"],
            "time_requirements_hours_week": opp["time_requirements"]["min_hours_per_week"],
            "part_time_feasible": opp["time_requirements"]["part_time_feasible"],
            "competition_evidence": ev["market_and_location"]["competition_note"],
            "risk_level": ev["risk_assessment"]["business_risk_summary"]["overall_level"],
            "data_uncertainty_level": ev["risk_assessment"]["data_uncertainty_summary"]["overall_level"],
            "operating_complexity": opp["complexity"],
            "break_even_sales_usd": ev["financial_feasibility"]["break_even_sales_usd"],
            "payback_scenarios_months": ev["financial_feasibility"]["payback_scenarios_months"],
            "location_suitability_score": ev["factor_contributions"]["location_suitability"]["raw_score"],
            "advantages": ev["positive_factors"],
            "disadvantages": ev["negative_factors"],
            "missing_information": ev["missing_information"],
        })

    cx_order = {"LOW": 1, "MEDIUM": 2, "HIGH": 3}
    best_match = max(entries, key=lambda x: (1 if x["eligibility_status"] == "ELIGIBLE" else 0, x["suitability_score"]))
    lowest_cap = min(entries, key=lambda x: x["total_required_capital_usd"])
    lowest_cx = min(entries, key=lambda x: (cx_order.get(x["operating_complexity"], 2), x["total_required_capital_usd"]))
    best_skill = max(entries, key=lambda x: (x["skill_score"] if x["skill_score"] is not None else -1.0, x["suitability_score"]))
    strongest_ev = max(entries, key=lambda x: (x["evidence_coverage_pct"], 1 if x["evidence_level"] in ("HIGH", "MODERATE") else 0))

    all_missing = sorted({m for e in entries for m in e["missing_information"]})[:6]

    return {
        "engine": "7.5",
        "compared_count": len(entries),
        "universally_best_declared": False,
        "neutrality_statement": (
            "No single business is universally best. Each option trades off capital requirement, "
            "operating complexity, skill fit, risk exposure, and unverified local demand."
        ),
        "neutrality_statement_km": (
            "គ្មានអាជីវកម្មណាមួយល្អបំផុតជាសកលសម្រាប់មនុស្សគ្រប់គ្នាទេ។ ជម្រើសនីមួយៗមានតុល្យភាពខុសគ្នារវាងដើមទុន ភាពស្មុគស្មាញ ជំនាញ និងហានិភ័យ។"
        ),
        "comparisons": entries,
        "tradeoff_highlights": {
            "best_profile_match": {
                "business_id": best_match["business_id"],
                "business_name": best_match["business_name"],
                "reason": f"Highest suitability score ({best_match['suitability_score']:.1f}/100, status: {best_match['eligibility_status']}).",
            },
            "lowest_initial_capital": {
                "business_id": lowest_cap["business_id"],
                "business_name": lowest_cap["business_name"],
                "reason": f"Lowest modeled total required capital (${lowest_cap['total_required_capital_usd']:,.2f}).",
            },
            "lowest_operating_complexity": {
                "business_id": lowest_cx["business_id"],
                "business_name": lowest_cx["business_name"],
                "reason": f"{lowest_cx['operating_complexity']} documented operating complexity.",
            },
            "best_skill_fit": {
                "business_id": best_skill["business_id"],
                "business_name": best_skill["business_name"],
                "reason": (
                    f"Skill compatibility score {best_skill['skill_score']:.2f}"
                    if best_skill["skill_score"] is not None
                    else "User skills not provided; add your skills to sharpen skill-fit comparison."
                ),
            },
            "strongest_supporting_evidence": {
                "business_id": strongest_ev["business_id"],
                "business_name": strongest_ev["business_name"],
                "reason": f"Evidence level {strongest_ev['evidence_level']} ({strongest_ev['evidence_coverage_pct']:.1f}% weighted coverage).",
            },
            "additional_information_needed": all_missing,
        },
    }


def generate_30_day_action_plan(
    *,
    business_id: str,
    profile: UserProfileV75 | dict[str, Any] | None = None,
    language: str | None = None,
) -> dict[str, Any]:
    """Phase 11: Business-specific 30-day preparation roadmap integrated with V7 planning/BMC/SWOT/exports."""
    opp = get_opportunity_by_id(business_id)
    if not opp:
        raise ValueError(f"Unknown business_id '{business_id}'.")

    prof_wrap = validate_and_enrich_profile(profile or {})
    p = prof_wrap["profile"]
    der = prof_wrap["derived"]
    lang = language or p.get("preferred_language") or "km"
    prov = p.get("province") or "Cambodia"
    b_en = opp["name_en"]
    b_km = opp["name_km"]
    eq_main = opp["required_equipment"][0] if opp["required_equipment"] else "core equipment"
    sup_main = opp["supplier_requirements"][0] if opp["supplier_requirements"] else "local wholesale suppliers"
    cust_main = ", ".join(opp["target_customers"][:2])
    top_risk = opp["risk_factors"][0] if opp["risk_factors"] else "demand uncertainty"
    st_min = opp["startup_cost_range_usd"]["min"]
    st_max = opp["startup_cost_range_usd"]["max"]
    unit_p = opp["unit_economics_assumptions_usd"]["selling_price"]

    weeks = [
        {
            "week": 1,
            "theme_en": f"Validate {b_en} Concept & Real Local Demand in {prov}",
            "theme_km": f"សប្តាហ៍ទី១៖ ផ្ទៀងផ្ទាត់គំនិត {b_km} និងតម្រូវការទីផ្សារជាក់ស្តែងនៅ {prov}",
            "tasks": [
                {
                    "title_en": f"Interview 10–15 target customers ({cust_main})",
                    "title_km": f"សម្ភាសអតិថិជនគោលដៅ ១០–១៥ នាក់ ({cust_main})",
                    "detail_en": f"Ask what they currently buy, what frustrates them, and whether they would pay around ${unit_p:,.2f} for {b_en}.",
                    "detail_km": f"សួរអំពីទម្លាប់ទិញបច្ចុប្បន្ន បញ្ហាដែលពួកគេជួប និងឆន្ទៈបង់ប្រាក់ប្រហែល ${unit_p:,.2f} សម្រាប់ {b_km}។",
                },
                {
                    "title_en": f"Audit 5 nearby {b_en} competitors in {prov}",
                    "title_km": f"ពិនិត្យគូប្រកួត {b_km} ចំនួន ៥ កន្លែងនៅ {prov}",
                    "detail_en": "Record real selling prices, peak customer hours, quality gaps, and online presence (Facebook/TikTok/Telegram).",
                    "detail_km": "កត់ត្រាតម្លៃលក់ជាក់ស្តែង ម៉ោងភ្ញៀវច្រើន ចំណុចខ្វះខាត និងការលក់តាមបណ្តាញសង្គម។",
                },
                {
                    "title_en": f"Collect real market price quotes to replace illustrative ${st_min:,.0f}–${st_max:,.0f} range",
                    "title_km": f"ប្រមូលតម្លៃទីផ្សារជាក់ស្តែងជំនួសតម្លៃសន្មត (${st_min:,.0f}–${st_max:,.0f})",
                    "detail_en": "Do not pay deposits yet — gather written price lists only.",
                    "detail_km": "កុំទាន់បង់ប្រាក់កក់នៅឡើយ — គ្រាន់តែប្រមូលតារាងតម្លៃដើម្បីផ្ទៀងផ្ទាត់។",
                },
            ],
        },
        {
            "week": 2,
            "theme_en": f"Verify Suppliers, Equipment & Operating Costs for {b_en}",
            "theme_km": f"សប្តាហ៍ទី២៖ ផ្ទៀងផ្ទាត់អ្នកផ្គត់ផ្គង់ ឧបករណ៍ និងចំណាយប្រតិបត្តិការសម្រាប់ {b_km}",
            "tasks": [
                {
                    "title_en": f"Compare at least 3 suppliers ({sup_main})",
                    "title_km": f"ប្រៀបធៀបអ្នកផ្គត់ផ្គង់យ៉ាងតិច ៣ កន្លែង ({sup_main})",
                    "detail_en": "Verify unit cost, minimum order quantity, delivery reliability, and backup supplier options.",
                    "detail_km": "ផ្ទៀងផ្ទាត់តម្លៃដុំ បរិមាណបញ្ជាទិញអប្បបរមា ភាពទៀងទាត់ដឹកជញ្ជូន និងអ្នកផ្គត់ផ្គង់បម្រុង។",
                },
                {
                    "title_en": f"Inspect equipment requirements ({eq_main})",
                    "title_km": f"ត្រួតពិនិត្យតម្រូវការឧបករណ៍ ({eq_main})",
                    "detail_en": "Check new vs reliable second-hand pricing, warranty, and local repair availability.",
                    "detail_km": "ប្រៀបធៀបតម្លៃឧបករណ៍ថ្មី និងមួយទឹកដែលមានគុណភាព ព្រមទាំងការធានា និងជាងជួសជុល។",
                },
                {
                    "title_en": f"Validate location & monthly fixed expenses ({', '.join(opp['applicable_location_types'][:2])})",
                    "title_km": "ផ្ទៀងផ្ទាត់ទីតាំង និងចំណាយថេរប្រចាំខែ",
                    "detail_en": f"Confirm actual rent/utilities/permits for {opp['business_model']} mode and enter verified figures into SmartRobor's Financial Simulator.",
                    "detail_km": "ផ្ទៀងផ្ទាត់ថ្លៃជួល ភ្លើង ទឹក និងការអនុញ្ញាតមូលដ្ឋាន រួចបញ្ចូលតួលេខពិតទៅក្នុងកម្មវិធីគណនាហិរញ្ញវត្ថុ។",
                },
            ],
        },
        {
            "week": 3,
            "theme_en": f"Build Minimum Viable Offering & Run Low-Cost Pilot ({b_en})",
            "theme_km": f"សប្តាហ៍ទី៣៖ រៀបចំផលិតផល/សេវាកម្ម និងសាកល្បងលក់ខ្នាតតូច ({b_km})",
            "tasks": [
                {
                    "title_en": f"Prepare starter offering & test pricing for {b_en}",
                    "title_km": "រៀបចំឈុតផលិតផល/សេវាកម្មដំបូង និងសាកល្បងតម្លៃ",
                    "detail_en": "Finalize 3–5 core items/packages, unit cost sheet, and KHQR/cash receipt tracking.",
                    "detail_km": "កំណត់ផលិតផល/សេវាកម្មស្នូល ៣–៥ មុខ តារាងថ្លៃដើម និងការកត់ត្រាប្រាក់ចំណូលតាម KHQR/សាច់ប្រាក់។",
                },
                {
                    "title_en": "Launch low-budget local & social marketing (Facebook / Telegram / TikTok)",
                    "title_km": "រៀបចំផែនការផ្សព្វផ្សាយចំណាយតិច (Facebook / Telegram / TikTok)",
                    "detail_en": f"Highlight your clear differentiator to address the primary risk ({top_risk}).",
                    "detail_km": f"បង្ហាញចំណុចពិសេសដើម្បីកាត់បន្ថយហានិភ័យចម្បង ({top_risk})។",
                },
                {
                    "title_en": "Run a 5–7 day small pilot (pre-orders, pop-up, or beta clients)",
                    "title_km": "សាកល្បងលក់ជាក់ស្តែង ៥–៧ ថ្ងៃ (តាមការកុម្ម៉ង់ ឬអតិថិជនសាកល្បង)",
                    "detail_en": "Measure actual daily orders, repeat interest, delivery/prep time, and real unit costs.",
                    "detail_km": "វាស់ស្ទង់ចំនួនបញ្ជាទិញជាក់ស្តែង ការទិញម្តងទៀត ពេលវេលាផលិត និងថ្លៃដើមពិតប្រាកដ។",
                },
            ],
        },
        {
            "week": 4,
            "theme_en": "Review Pilot Evidence, Stress-Test Finances & Go / Adjust / Postpone Decision",
            "theme_km": "សប្តាហ៍ទី៤៖ វាយតម្លៃលទ្ធផលសាកល្បង កែសម្រួលហិរញ្ញវត្ថុ និងសម្រេចចិត្ត",
            "tasks": [
                {
                    "title_en": "Review pilot customer feedback and repeat-purchase behavior",
                    "title_km": "ពិនិត្យមតិយោបល់អតិថិជន និងអត្រាទិញម្តងទៀត",
                    "detail_en": "Identify which items sold best, which caused complaints, and whether pricing covered real costs.",
                    "detail_km": "កំណត់ផលិតផលដែលលក់ដាច់ ចំណុចត្រូវកែលម្អ និងផ្ទៀងផ្ទាត់ថាតម្លៃលក់គ្របដណ្តប់ថ្លៃដើមពិត។",
                },
                {
                    "title_en": "Re-run SmartRobor Conservative (-25% sales) & Rent (+20%) stress tests with pilot numbers",
                    "title_km": "គណនាសម្ពាធហិរញ្ញវត្ថុឡើងវិញដោយប្រើតួលេខពីការសាកល្បង (-២៥% ការលក់)",
                    "detail_en": "Confirm that your emergency reserve remains untouched and break-even daily units are realistic.",
                    "detail_km": "ធានាថាប្រាក់បម្រុងគ្រាអាសន្ននៅតែត្រូវបានការពារ ហើយចំណុចរួចថ្លៃដើមអាចសម្រេចបាន។",
                },
                {
                    "title_en": "Make disciplined Launch / Adjust / Postpone decision & export full V7 Business Plan",
                    "title_km": "សម្រេចចិត្ត ចាប់ផ្តើម / កែសម្រួល / ពន្យារពេល និងនាំចេញផែនការអាជីវកម្ម V7",
                    "detail_en": "Launch only if pilot margins and cash runway pass; otherwise adjust scope or postpone to save capital.",
                    "detail_km": "ចាប់ផ្តើមលុះត្រាតែលទ្ធផលសាកល្បង និងលំហូរសាច់ប្រាក់មានសុវត្ថិភាព បើមិនដូច្នេះទេសូមកែសម្រួល ឬពន្យារពេល។",
                },
            ],
        },
    ]

    return {
        "engine": "7.5",
        "business_id": opp["business_id"],
        "business_name": b_en,
        "business_name_km": b_km,
        "province": prov,
        "language": lang,
        "available_capital_usd": der["available_capital_usd"],
        "emergency_reserve_usd": der["emergency_reserve_usd"],
        "weeks": weeks,
        "v7_planning_integration": {
            "create_project_endpoint": "/api/v7/projects",
            "wizard_ui_hash": "#wizard7",
            "supported_artifacts": [
                "17-section AI Business Plan",
                "Business Model Canvas (BMC)",
                "SWOT Analysis",
                "PDF Export",
                "DOCX Export",
                "Interactive 13-Sheet XLSX Financial Workbook",
            ],
            "prefill_payload": {
                "project_name": f"{b_en} — {prov} Plan",
                "business_name": b_en,
                "business_category": opp["taxonomy_id"],
                "province": prov if prov != "Cambodia" else "Phnom Penh",
                "investment_budget": der["investment_budget_usd"] or opp["startup_cost_range_usd"]["base"],
                "emergency_reserve": der["emergency_reserve_usd"] or 0.0,
                "currency": "USD",
                "available_premises": p.get("premises") or "rent",
                "preferred_language": lang,
            },
        },
        "safety_guarantee": (
            "Advisory preparation roadmap only. SmartRobor NEVER initiates purchases, business registrations, "
            "lease signatures, or financial transactions automatically."
        ),
    }
