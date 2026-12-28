"""V7 Personalized Intelligent SWOT Analysis.

Strictly separates OBSERVED_EVIDENCE and USER_INPUT from AI_HYPOTHESIS.
Never assumes customer demand exists or claims unverified competitive advantages.
"""

from __future__ import annotations

import uuid


def _swot_item(
    description: str,
    reason: str,
    evidence_source: str | None,
    suggested_action: str,
    priority: str,
    verification_status: str,
) -> dict:
    return {
        "id": "swot_" + uuid.uuid4().hex[:8],
        "description": description,
        "reason": reason,
        "evidence_source": evidence_source,
        "suggested_action": suggested_action,
        "priority": priority,
        "verification_status": verification_status,
    }


def generate_swot(
    project_data: dict,
    financial: dict | None = None,
    market: dict | None = None,
    suppliers: dict | None = None,
) -> dict:
    strengths, weaknesses, opportunities, threats = [], [], [], []
    prov = project_data.get("province", "Cambodia")
    premises = project_data.get("available_premises")
    skills = project_data.get("skills") or []
    equip = project_data.get("existing_equipment") or []
    exp = project_data.get("experience_years")
    hrs = project_data.get("working_hours_per_week")
    btype = project_data.get("business_type", "PHYSICAL")

    # STRENGTHS (grounded in user inputs only)
    if premises in ("own", "home"):
        strengths.append(
            _swot_item(
                "Zero monthly rent burden through owned or home premises.",
                f"User reported premises='{premises}', removing recurring lease costs.",
                "User business profile",
                "Maintain property upkeep budget and verify zoning/signage rules.",
                "HIGH",
                "USER_INPUT",
            )
        )
    if skills:
        strengths.append(
            _swot_item(
                f"Founder brings relevant skills: {', '.join(skills)}.",
                "Direct owner skills reduce initial hiring and training overhead.",
                "User entrepreneur profile",
                "Document core service workflows so quality stays consistent as volume grows.",
                "MEDIUM",
                "USER_INPUT",
            )
        )
    if equip:
        strengths.append(
            _swot_item(
                f"Existing equipment available ({', '.join(equip[:4])}).",
                "Pre-owned equipment lowers initial capital outlay.",
                "User entrepreneur profile",
                "Inspect condition and maintenance needs before launch.",
                "MEDIUM",
                "USER_INPUT",
            )
        )
    if exp is not None and exp >= 2:
        strengths.append(
            _swot_item(
                f"Prior industry experience ({exp:g} years).",
                "Experienced operators manage supplier and cost risks more effectively.",
                "User entrepreneur profile",
                "Apply lessons learned to vendor negotiation and daily quality controls.",
                "MEDIUM",
                "USER_INPUT",
            )
        )
    if financial and financial.get("status") == "COMPUTED" and financial["capital_summary"]["affordable"]:
        strengths.append(
            _swot_item(
                "Capital meets simulated/user-defined startup and working-capital requirements.",
                f"Available capital covers total required ({financial['currency']} {financial['capital_summary']['total_required_capital']:,.2f}) while keeping emergency reserve untouched.",
                "Deterministic V7 Financial Engine",
                "Keep emergency reserve in a separate account from business operating cash.",
                "HIGH",
                "OBSERVED_EVIDENCE",
            )
        )
    if not strengths:
        strengths.append(
            _swot_item(
                "Flexible early-stage structure able to iterate before committing large capital.",
                "No fixed assets or specific skills recorded yet — hypothesis only.",
                None,
                "Complete skills, equipment, and unique selling proposition fields to identify concrete strengths.",
                "MEDIUM",
                "AI_HYPOTHESIS",
            )
        )

    # WEAKNESSES
    if exp is None or exp < 1:
        weaknesses.append(
            _swot_item(
                "Limited or unrecorded prior operating experience.",
                "First-time operators face higher execution, pricing, and cash-control risk.",
                "User entrepreneur profile",
                "Run a small pilot or seek mentorship from an established local operator.",
                "HIGH",
                "USER_INPUT",
            )
        )
    if hrs is not None and hrs < 25:
        weaknesses.append(
            _swot_item(
                f"Limited owner availability ({hrs:g} hours/week).",
                "Part-time schedules constrain opening hours unless supported by staff or online workflows.",
                "User entrepreneur profile",
                "Align operating hours with peak customer times or focus on appointment/online orders.",
                "HIGH",
                "USER_INPUT",
            )
        )
    if not financial or financial.get("status") != "COMPUTED":
        weaknesses.append(
            _swot_item(
                "Incomplete financial assumptions.",
                "Startup, expense, or product pricing inputs are missing.",
                "V7 Financial Engine audit",
                "Obtain real vendor quotes and complete Steps 5–6 before committing funds.",
                "HIGH",
                "OBSERVED_EVIDENCE",
            )
        )
    elif financial["capital_summary"]["funding_gap"] > 0:
        weaknesses.append(
            _swot_item(
                f"Funding gap of {financial['currency']} {financial['capital_summary']['funding_gap']:,.2f}.",
                "Available capital after reserve does not cover total required startup + working capital.",
                "Deterministic V7 Financial Engine",
                "Reduce initial scope/equipment cost, stage launch phases, or build additional savings.",
                "HIGH",
                "OBSERVED_EVIDENCE",
            )
        )
    if project_data.get("latitude") is None and btype == "PHYSICAL":
        weaknesses.append(
            _swot_item(
                "Exact street-level site coordinates not yet verified.",
                "Province-level screening cannot measure micro-location foot traffic or nearby OSM peers.",
                "V7 Geographic Audit",
                "Shortlist 2–3 physical sites and count pedestrian/vehicle traffic at peak hours.",
                "MEDIUM",
                "OBSERVED_EVIDENCE",
            )
        )

    # OPPORTUNITIES (explicitly labeled as hypotheses unless observed)
    census_cnt = (market or {}).get("economic_census_2022", {}).get("total_establishments")
    if census_cnt:
        opportunities.append(
            _swot_item(
                f"Established provincial commercial ecosystem in {prov} ({census_cnt:,} census establishments in 2022).",
                "Broad commercial presence indicates general economic activity (NOT guaranteed buyer demand for this business).",
                "Economic Census 2022 (NIS Cambodia)",
                "Conduct 20–30 structured buyer interviews in target neighborhoods to verify actual demand.",
                "MEDIUM",
                "OBSERVED_EVIDENCE",
            )
        )
    opportunities.append(
        _swot_item(
            "Low-cost digital discovery via Facebook, TikTok, and Telegram channels.",
            "Hypothesis: Cambodian SMEs frequently test offers online before expanding fixed overhead.",
            None,
            "Test pre-orders or small ad campaigns to measure real customer inquiry cost before scaling.",
            "MEDIUM",
            "AI_HYPOTHESIS",
        )
    )
    sup_moc = len((suppliers or {}).get("directory_candidates", {}).get("MoC", []))
    if sup_moc > 0:
        opportunities.append(
            _swot_item(
                f"{sup_moc} registered MoC directory candidate(s) available for supplier outreach in {prov}.",
                "Multiple potential vendors allow comparative quoting (availability and pricing unverified).",
                "MoC Business Directory Snapshot",
                "Request written quotations from at least 3 independent suppliers.",
                "MEDIUM",
                "OBSERVED_EVIDENCE",
            )
        )

    # THREATS
    osm_same = (market or {}).get("osm_mapped_layer", {}).get("same_category_mapped_in_province")
    if osm_same is not None:
        threats.append(
            _swot_item(
                f"{osm_same} mapped OSM peer(s) recorded in {prov} (actual unmapped competitors may be higher).",
                "OSM map coverage is partial and excludes unmapped informal operators; 0 mapped peers does not mean 0 competitors.",
                "OpenStreetMap Snapshot (2026-12-18)",
                "Perform physical street survey of direct and indirect competitors within 1–3 km.",
                "HIGH",
                "OBSERVED_EVIDENCE",
            )
        )
    threats.append(
        _swot_item(
            "Unverified customer demand and price sensitivity.",
            "No live buyer survey or validated sales data exists for this venture yet.",
            "SmartRobor Data Limitation Audit",
            "Run stress tests (-20% and -30% revenue) and validate break-even daily customer targets.",
            "HIGH",
            "OBSERVED_EVIDENCE",
        )
    )
    threats.append(
        _swot_item(
            "Input cost inflation, rent escalation, or single-supplier disruption.",
            "Hypothesis: rising ingredient, utility, or lease costs can erode contribution margin quickly.",
            None,
            "Maintain at least two backup suppliers and negotiate clear lease renewal caps.",
            "MEDIUM",
            "AI_HYPOTHESIS",
        )
    )

    return {
        "strengths": strengths,
        "weaknesses": weaknesses,
        "opportunities": opportunities,
        "threats": threats,
        "methodology_note": (
            "Each SWOT item separates OBSERVED_EVIDENCE / USER_INPUT from AI_HYPOTHESIS. "
            "No market demand or competitive superiority is assumed without evidence."
        ),
    }
