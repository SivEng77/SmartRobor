"""Phase 8: Claim-Level Evidence & Source Relevance Verification Engine (V7.5.1).

Replaces naive source-count checks with structured claim-level validation.
Every factual claim emitted by SmartRobor is audited with:
- claim_id, claim_text, source_id, source_type, supporting_field, geographic_coverage,
  source_date, retrieval_date, evidence_status, known_limitations.

Strict Evidence Status Taxonomy:
- DIRECTLY_SUPPORTED
- DERIVED_FROM_VERIFIED_DATA
- USER_PROVIDED
- DOCUMENTED_ASSUMPTION
- INSUFFICIENT_EVIDENCE
- UNSUPPORTED
"""

from __future__ import annotations

import datetime
from typing import Any

EVIDENCE_STATUSES = (
    "DIRECTLY_SUPPORTED",
    "DERIVED_FROM_VERIFIED_DATA",
    "USER_PROVIDED",
    "DOCUMENTED_ASSUMPTION",
    "INSUFFICIENT_EVIDENCE",
    "UNSUPPORTED",
)

# Valid source-to-claim-type mapping (prevents unrelated citations from passing!)
ALLOWED_SOURCE_FOR_CLAIM: dict[str, set[str]] = {
    "registration_count": {"moc_company_registry"},
    "observed_competitors": {"osm_mapped_poi"},
    "provincial_macro_context": {"economic_census_2022"},
    "survey_research_finding": {"world_bank_isbs_2024"},
    "user_profile_input": {"user_profile"},
    "financial_calculation": {"deterministic_decimal_engine"},
    "cost_assumption": {"catalog_template_simulated", "catalog_assumption_documented", "user_profile"},
}


def build_and_verify_recommendation_claims(
    *,
    opp: dict[str, Any],
    prof_wrap: dict[str, Any],
    fin_data: dict[str, Any],
    loc_data: dict[str, Any] | None,
) -> dict[str, Any]:
    """Generate and validate structured claim-level evidence records for one recommendation."""
    today = datetime.date.today().isoformat()
    p = prof_wrap["profile"]
    der = prof_wrap["derived"]
    prov = p.get("province") or "National (province unspecified)"
    bid = opp["business_id"]
    claims: list[dict[str, Any]] = []

    def _add(
        *,
        suffix: str,
        claim_type: str,
        claim_text: str,
        source_id: str,
        source_type: str,
        supporting_field: str,
        geographic_coverage: str,
        source_date: str,
        status: str,
        limitations: str,
    ) -> None:
        source_matches_claim = source_id in ALLOWED_SOURCE_FOR_CLAIM.get(claim_type, set())
        final_status = status if source_matches_claim else "UNSUPPORTED"
        claims.append({
            "claim_id": f"{bid}:{suffix}",
            "claim_type": claim_type,
            "claim_text": claim_text,
            "source_id": source_id,
            "source_type": source_type,
            "supporting_field": supporting_field,
            "geographic_coverage": geographic_coverage,
            "source_date": source_date,
            "retrieval_date": today,
            "evidence_status": final_status,
            "source_relevant_to_claim": source_matches_claim,
            "known_limitations": limitations,
        })

    # Claim 1: Available investment capital (USER_PROVIDED / DERIVED)
    if der["available_capital_usd"] is not None:
        _add(
            suffix="available_capital",
            claim_type="user_profile_input",
            claim_text=f"Available investment capital is ${der['available_capital_usd']:,.2f} (after protecting ${der['emergency_reserve_usd'] or 0.0:,.2f} reserve).",
            source_id="user_profile",
            source_type="USER_INPUT",
            supporting_field="profile.investment_budget - profile.emergency_reserve",
            geographic_coverage=prov,
            source_date=today,
            status="USER_PROVIDED",
            limitations="Self-reported entrepreneur financial input; reserve protection assumed unchanged.",
        )

    # Claim 2: Startup & working capital financial calculation (DOCUMENTED_ASSUMPTION + Deterministic Formula)
    eq_src = "catalog_template_simulated" if opp["evidence_quality"] == "SIMULATED" else "catalog_assumption_documented"
    _add(
        suffix="required_capital_assumption",
        claim_type="cost_assumption",
        claim_text=(
            f"Modeled total required capital for {opp['name_en']} ({fin_data['operating_configuration']}) is "
            f"${fin_data['total_required_capital_usd']:,.2f} "
            f"(startup ${fin_data['startup_cost_usd']:,.2f} after ${fin_data['existing_equipment_deduction_usd']:,.2f} owned-equipment deduction "
            f"+ working capital ${fin_data['working_capital_usd']:,.2f})."
        ),
        source_id=eq_src,
        source_type=opp["evidence_quality"],
        supporting_field=f"catalog[{bid}].cost_structure + Decimal(startup + wc)",
        geographic_coverage="Illustrative Cambodia USD baseline (not province-indexed)",
        source_date=opp["last_verification_date"],
        status="DOCUMENTED_ASSUMPTION",
        limitations="Illustrative financial assumption only — NOT field-verified local market prices; confirm vendor quotes.",
    )

    # Claim 3: Break-even & operating formula calculation (DERIVED_FROM_VERIFIED_DATA / deterministic formula)
    be = fin_data.get("break_even_sales_usd")
    _add(
        suffix="financial_formula_consistency",
        claim_type="financial_calculation",
        claim_text=(
            f"Deterministic break-even sales is ${be:,.2f}/month under modeled unit assumptions."
            if be is not None
            else "Break-even sales is undefined under non-positive contribution margin."
        ),
        source_id="deterministic_decimal_engine",
        source_type="DETERMINISTIC_FORMULA",
        supporting_field="monthly_fixed / unit_contribution_margin_ratio",
        geographic_coverage="Model-level arithmetic",
        source_date=today,
        status="DOCUMENTED_ASSUMPTION",
        limitations="Arithmetic is exact (Decimal), but underlying selling price and unit cost remain illustrative assumptions.",
    )

    # Claim 4: Observed OSM mapped competitors (ONLY if province provided)
    if loc_data is not None:
        osm_n = loc_data["observed_mapped_businesses_osm"]["province_same_category_pois"]
        osm_tot = loc_data["observed_mapped_businesses_osm"]["province_total_pois"]
        _add(
            suffix="osm_observed_peers",
            claim_type="observed_competitors",
            claim_text=f"OpenStreetMap records {osm_n or 0} mapped '{opp['osm_category_key']}' peers out of {osm_tot:,} total mapped POIs in {prov}.",
            source_id="osm_mapped_poi",
            source_type="OBSERVED_CROWDSOURCED",
            supporting_field="datasets/v4/directory.sqlite (source='OSM')",
            geographic_coverage=prov,
            source_date="2025",
            status="DIRECTLY_SUPPORTED" if osm_tot > 0 else "INSUFFICIENT_EVIDENCE",
            limitations="Crowdsourced map coverage is incomplete in rural areas; OSM count does NOT measure customer demand.",
        )

        # Claim 5: MoC registered companies (strictly registration count, NEVER profitability or active status)
        moc_n = loc_data["registered_companies_moc"]["matching_similar_count"]
        _add(
            suffix="moc_registered_count",
            claim_type="registration_count",
            claim_text=f"Ministry of Commerce extract contains {moc_n:,} registered companies matching related keywords in {prov} (no GPS; operating status unverified).",
            source_id="moc_company_registry",
            source_type="OBSERVED_ADMINISTRATIVE",
            supporting_field="datasets/v4/directory.sqlite (source='MoC')",
            geographic_coverage=prov,
            source_date="2024–2025",
            status="DIRECTLY_SUPPORTED",
            limitations="Administrative registration only — does NOT confirm active operation, GPS location, or profitability.",
        )

        # Claim 6: Economic Census 2022 provincial macro establishments
        est = loc_data["estimated_geographic_context_census_2022"]["province_establishments_2022"]
        _add(
            suffix="census_2022_macro",
            claim_type="provincial_macro_context",
            claim_text=f"NIS Economic Census 2022 reports {est:,} total economic establishments in {prov}." if est else f"Census count unavailable for {prov}.",
            source_id="economic_census_2022",
            source_type="OBSERVED_OFFICIAL",
            supporting_field="datasets/processed/economic_census_clean.csv",
            geographic_coverage=prov,
            source_date="2022",
            status="DIRECTLY_SUPPORTED" if est else "INSUFFICIENT_EVIDENCE",
            limitations="Macro provincial aggregate only — cannot verify neighborhood demand or street foot traffic.",
        )
    else:
        _add(
            suffix="missing_geographic_context",
            claim_type="observed_competitors",
            claim_text="Local competition and market context cannot be verified because no province or GPS coordinates were provided.",
            source_id="osm_mapped_poi",
            source_type="OBSERVED_CROWDSOURCED",
            supporting_field="None",
            geographic_coverage="Unspecified",
            source_date="2025",
            status="INSUFFICIENT_EVIDENCE",
            limitations="Provide a Cambodian province (and optionally GPS) to enable local OSM/MoC/Census verification.",
        )

    from src.v7_6.claim_verifier import verify_claim_against_content

    verified_claims = [
        verify_claim_against_content(
            c,
            context_data={
                "expected_available_capital": der["available_capital_usd"],
                "expected_moc_count": loc_data["registered_companies_moc"]["matching_similar_count"] if loc_data else None,
            },
        )
        for c in claims
    ]
    verifiable = [c for c in verified_claims if c["evidence_status"] != "INSUFFICIENT_EVIDENCE"]
    supported = [
        c for c in verifiable
        if c["evidence_status"] in ("DIRECTLY_SUPPORTED", "DERIVED_FROM_VERIFIED_DATA", "USER_PROVIDED", "DOCUMENTED_ASSUMPTION")
        and c["source_relevant_to_claim"]
        and c["content_verified"]
    ]
    unsupported = [c for c in verified_claims if c["evidence_status"] == "UNSUPPORTED" or not c["source_relevant_to_claim"] or not c["content_verified"]]
    direct_obs = [c for c in verified_claims if c["evidence_status"] == "DIRECTLY_SUPPORTED" and c["content_verified"]]

    return {
        "total_claims": len(verified_claims),
        "verifiable_claims": len(verifiable),
        "supported_claims": len(supported),
        "directly_supported_observed_claims": len(direct_obs),
        "unsupported_claims": len(unsupported),
        "content_verified_all": all(c["content_verified"] for c in verifiable),
        "support_rate_pct": round(100.0 * len(supported) / len(verifiable), 2) if verifiable else None,
        "claims": verified_claims,
    }
