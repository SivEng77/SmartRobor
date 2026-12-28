"""V6.6 Explainable Multi-Factor Recommendation Scoring Engine.

Separates:
  1. Hard eligibility rules
  2. Multi-factor suitability score (transparent factor contributions, no double counting)
  3. Evidence coverage (% of weights backed by available signals + explicit available/unavailable lists)
  4. Data confidence (honest tier; never HIGH while startup templates remain simulated)
  5. Risk assessment
"""

from __future__ import annotations

import json
import math
import uuid
from decimal import ROUND_CEILING, ROUND_DOWN, Decimal as D
from typing import Literal

from pydantic import Field

from src.directory import OSM, ROOT
from src.financial_engine import Finance, Strict, calculate
from src.v5.screening import catalog, census, km_names
from src.v6.advisor import risks as v6_risks
from src.v6.engine import evidence as mapped_evidence
from src.v6.engine import financial as FINANCIAL_FIELDS
from src.v6.engine import summary as profile_summary
from src.v6_5.data import DATA as V65_DATA
from src.v6_5.data import normalize
from src.v6_5.planning import aliases, canonical, taxonomy

from .finance import ProfileV66

CONFIG = json.loads((ROOT / "config/v66.json").read_bytes())
DEFAULT_WEIGHTS: dict[str, int] = CONFIG["scoring"]["weights"]
CATEGORY_PROFILES: dict[str, dict] = CONFIG["scoring"]["category_profiles"]

# Broad sector aliases (e.g., excluding "food" excludes all Food and beverage templates)
FOOD_CATEGORIES = {k for k in catalog if OSM.get(k) == "Food and beverage"}
SKILL_SYNONYMS: dict[str, list[str]] = {
    "barista": ["barista", "coffee", "cafe", "កាហ្វេ", "ឆុងកាហ្វេ"],
    "cooking": ["cooking", "cook", "chef", "food", "kitchen", "ធ្វើម្ហូប", "ចុងភៅ", "ម្ហូប"],
    "retail": ["retail", "shop", "store", "selling", "លក់ដូរ", "លក់រាយ", "លក់"],
    "sales": ["sales", "selling", "marketing", "លក់", "ទីផ្សារ"],
    "fashion": ["fashion", "clothing", "clothes", "sewing", "tailor", "ខោអាវ", "សម្លៀកបំពាក់"],
    "mechanic": ["mechanic", "repair", "car", "auto", "motor", "ជួសជុលរថយន្ត", "មេកានិច"],
    "it": [
        "it",
        "computer",
        "laptop",
        "software",
        "coding",
        "programming",
        "tech",
        "computer repair",
        "pc repair",
        "កុំព្យូទ័រ",
        "ជួសជុលកុំព្យូទ័រ",
        "បច្ចេកវិទ្យា",
        "អាយធី",
    ],
    "hospitality": ["hospitality", "hotel", "tourism", "guest", "បដិសណ្ឋារកិច្ច", "ទេសចរណ៍"],
    "pharmacy": ["pharmacy", "pharmacist", "medicine", "ឱសថ", "ឱសថការី"],
    "medicine": ["doctor", "nurse", "medical", "clinic", "healthcare", "ពេទ្យ", "សុខាភិបាល"],
    "bartending": ["bar", "bartender", "bartending", "drinks", "cocktail"],
    "customer service": ["customer service", "communication", "service", "សេវាកម្ម"],
    "management": ["management", "accounting", "finance", "គ្រប់គ្រង", "គណនេយ្យ"],
}

# Discoverable non-template category matching for skills/interests (transparently marked UNAVAILABLE costs)
DISCOVERABLE_SKILL_MAP: dict[str, list[str]] = {
    "it": ["office_it", "computer", "mobile_phone", "electronics", "620"],
    "computer": ["office_it", "computer", "mobile_phone", "electronics", "620"],
    "repair": ["car_repair", "computer", "mobile_phone", "452"],
    "beauty": ["hairdresser", "beauty", "cosmetics"],
    "logistics": ["office_logistics", "car_rental", "492", "493"],
    "education": ["851", "852", "853", "854", "855"],
    "creative": ["craft", "office_advertising_agency"],
    "agriculture": ["011", "012", "013", "014", "016"],
}


class RecommendationRequestV66(Strict):
    profile: ProfileV66
    top_n: Literal[1, 2, 3, 5, 10] = 5
    strategy: Literal["balanced", "diverse"] = "balanced"
    weights: dict[str, float] | None = None
    cheap: bool = False


def expand_exclusions(raw_exclusions: list[str]) -> set[str]:
    """Expand category and broad-sector exclusions (e.g. 'food', 'ម្ហូបអាហារ') without over-matching 'fast_food'."""
    out: set[str] = set()
    for item in raw_exclusions:
        norm = normalize(item)
        # Never treat specific category 'fast_food' as a broad sector 'food' exclusion (BUG-15 fix!)
        if norm in catalog:
            out.add(norm)
            continue
        if any(
            tok in norm
            for tok in ("food", "beverage", "restaurant_all", "ម្ហូប", "អាហារ", "ភេសជ្ជៈ")
        ):
            out.update(FOOD_CATEGORIES)
        canon = canonical(item)
        out.add(canon)
    return out


def _normalize_user_skills(raw_skills: list[str]) -> set[str]:
    tokens: set[str] = set()
    for s in raw_skills:
        ns = normalize(s)
        if not ns:
            continue
        tokens.add(ns)
        for canon_skill, syns in SKILL_SYNONYMS.items():
            if any(normalize(w) in ns or ns in normalize(w) for w in syns):
                tokens.add(canon_skill)
    return tokens


def _financial_feasibility_score(available: D, total_required: D) -> float:
    """Concave capital-sufficiency score in [0.50, 1.00] for already-eligible businesses.

    Replaces the flawed linear `spare / available` ratio that gave 19.25/100 for a
    genuinely affordable business with 3 months of working capital already funded.
    - At ratio 1.00 (exact fit, $0 spare): 0.50
    - At ratio 1.24 ($4,000 / $3,230): ~0.71
    - At ratio 1.50: ~0.82
    - At ratio 2.00+: ~0.93–1.00
    """
    if available <= 0 or total_required <= 0:
        return 0.50
    ratio = float(available / total_required)
    excess = max(0.0, ratio - 1.0)
    # Smooth concave saturation: 0.50 + 0.50 * (1 - exp(-2.2 * excess))
    return round(min(1.0, 0.50 + 0.50 * (1.0 - math.exp(-2.2 * excess))), 4)


def _experience_score(years: float, recommended: float, complexity: str) -> float:
    if years >= recommended:
        return 1.0 if years >= recommended + 1.0 else 0.90
    gap = recommended - years
    if complexity == "LOW":
        return round(max(0.65, 0.90 - 0.15 * gap), 4)
    if complexity == "MEDIUM":
        return round(max(0.40, 0.85 - 0.18 * gap), 4)
    return round(max(0.20, 0.80 - 0.15 * gap), 4)


def _working_hours_score(hours: float | None, schedule: str | None, meta: dict) -> float | None:
    if hours is None and not schedule:
        return None
    sched = normalize(schedule or "")
    is_part_time = bool(
        (hours is not None and hours <= 28)
        or any(k in sched for k in ("part", "evening", "weekend", "student", "ក្រៅម៉ោង", "ពេលល្ងាច", "និស្សិត"))
    )
    is_evening = any(k in sched for k in ("evening", "night", "ពេលល្ងាច", "យប់"))
    min_h = meta["min_hours_week"]

    if hours is not None:
        ratio = min(1.0, hours / max(1.0, float(min_h)))
        base = 0.35 + 0.65 * ratio
    else:
        base = 0.65

    if is_part_time:
        if meta["part_time_feasible"]:
            base = max(base, 0.82)
        else:
            base = min(base, 0.38)
    if is_evening:
        if meta["evening_compatible"]:
            base = min(1.0, base + 0.10)
        else:
            base = max(0.20, base - 0.20)
    return round(max(0.15, min(1.0, base)), 4)


def _complexity_score(p: ProfileV66, meta: dict) -> float | None:
    has_signal = any(
        x is not None for x in (p.employees, p.risk_tolerance, p.complexity)
    )
    if not has_signal:
        return None
    comp = meta["complexity"]
    score = 0.70
    if p.complexity:
        pref = p.complexity.upper()
        if pref == comp:
            score = 0.95
        elif pref == "LOW" and comp == "HIGH":
            score = 0.25
        elif pref == "LOW" and comp == "MEDIUM":
            score = 0.55
    if p.employees is not None:
        if comp == "HIGH" and p.employees == 0:
            score = min(score, 0.35)
        elif comp == "LOW" and p.employees <= 2:
            score = max(score, 0.85)
    if p.risk_tolerance == "LOW":
        score = score * (1.0 if comp == "LOW" else 0.78 if comp == "MEDIUM" else 0.55)
    elif p.risk_tolerance == "HIGH" and comp in ("MEDIUM", "HIGH"):
        score = min(1.0, score + 0.08)
    return round(max(0.15, min(1.0, score)), 4)


def _equipment_premises_score(p: ProfileV66, meta: dict) -> float | None:
    if p.premises is None and not p.equipment:
        return None
    parts = []
    if p.premises is not None:
        # Property ownership lowers ongoing lease vulnerability; rent is normal baseline
        parts.append(0.90 if p.premises == "own" else 0.60)
    if p.equipment:
        user_eq = {normalize(e) for e in p.equipment if normalize(e)}
        biz_eq = {normalize(e) for e in meta["equipment"]}
        overlap = sum(1 for u in user_eq if any(u in b or b in u for b in biz_eq))
        parts.append(min(1.0, 0.45 + 0.25 * overlap) if overlap else 0.35)
    return round(sum(parts) / len(parts), 4)


def _location_compatibility_score(p: ProfileV66, meta: dict) -> float | None:
    if not p.province:
        return None
    prov_info = census().get(p.province, {})
    est = float(prov_info.get("total_establishments") or 0)
    # Normalize establishment scale across 25 jurisdictions (log-scaled, 0.45..0.85)
    # Explicitly represents administrative context availability & commercial density, NOT demand.
    urban_index = min(1.0, math.log1p(est) / math.log1p(160000))
    affinity = meta["urban_affinity"]
    alignment = 1.0 - abs(urban_index - affinity) * 0.5
    precision_bonus = 0.08 if p.latitude is not None and p.longitude is not None else 0.0
    return round(max(0.40, min(0.92, alignment * 0.82 + precision_bonus)), 4)


def _market_evidence_score(p: ProfileV66) -> float | None:
    """Descriptive evidence availability only — NEVER treats unknown demand as high demand."""
    if not p.province:
        return None
    prov_info = census().get(p.province, {})
    if not prov_info.get("total_establishments"):
        return None
    # Strictly capped at 0.55 because census/registrations are descriptive context, NOT buyer demand
    return 0.55


def _competition_evidence_score(count: int | None, province_given: bool) -> tuple[float | None, str]:
    """Balanced competition context: never treats 0 mapped records as an attractive market."""
    if not province_given:
        return None, "Province not specified; mapped competition unavailable."
    if count is None or count == 0:
        return (
            0.45,
            "Zero mapped OSM records in this scope. May reflect incomplete map coverage or weak local activity — NOT automatic opportunity.",
        )
    if count <= 10:
        return 0.72, f"{count} mapped OSM peer(s) indicate an existing local category without extreme map density."
    if count <= 50:
        return 0.65, f"{count} mapped OSM peers indicate active established presence; differentiation required."
    if count <= 150:
        return 0.52, f"{count} mapped OSM peers indicate high mapped concentration; verify micro-location."
    return 0.42, f"{count} mapped OSM peers indicate very dense mapped presence in this province."


def _match_discoverable_opportunities(p: ProfileV66, excluded_set: set[str]) -> list[dict]:
    """Surface matching non-template categories from the 115-category taxonomy (e.g. IT/computer repair)."""
    user_skills = _normalize_user_skills(p.skills)
    prefs = {canonical(c) for c in (p.preferred_categories + p.interests)}
    candidate_ids: list[str] = []
    for sk in user_skills:
        candidate_ids.extend(DISCOVERABLE_SKILL_MAP.get(sk, []))
    for pref in prefs:
        if pref not in catalog:
            candidate_ids.append(pref)

    if not candidate_ids and p.business_type in ("ONLINE", "HYBRID"):
        candidate_ids.extend(["office_it", "computer", "office_advertising_agency", "craft"])

    seen = set()
    matches = []
    tax_by_id = {r["id"]: r for r in taxonomy}
    for cid in candidate_ids:
        if cid in seen or cid in catalog or cid in excluded_set:
            continue
        row = tax_by_id.get(cid)
        if not row:
            continue
        seen.add(cid)
        matches.append(
            {
                "business_id": row["id"],
                "business_name": row.get("name_en") or row.get("name") or row["id"],
                "business_name_km": row.get("name_km") or row.get("name") or row["id"],
                "group": row.get("group", "Other"),
                "evidence_status": "UNAVAILABLE",
                "financial_template_available": False,
                "reason": "Matches user skills/preferences or online mode, but no verified or simulated startup cost template exists.",
                "recommended_action": "Use the V6.6 Interactive Financial Assumption Builder (/api/v6_6/financial/simulate) with your own equipment, inventory, and operating cost quotes.",
            }
        )
    return matches[:6]


def validate_weights(w: dict[str, float]) -> dict[str, float]:
    expected = set(DEFAULT_WEIGHTS)
    if set(w) != expected:
        raise ValueError(f"Weights must define exact keys: {sorted(expected)}")
    if any(not math.isfinite(v) or v < 0 for v in w.values()):
        raise ValueError("All weights must be finite and non-negative")
    total = sum(w.values())
    if abs(total - 100.0) > 1e-6:
        raise ValueError(f"Weights must sum to 100 (got {total})")
    if w["financial_feasibility"] <= 0:
        raise ValueError("financial_feasibility weight must be positive")
    return w


def recommend_v66(req: RecommendationRequestV66) -> dict:
    """Run V6.6 explainable multi-factor ranking with strict separation of eligibility, suitability, coverage, confidence & risk."""
    p = req.profile
    w = validate_weights(req.weights) if req.weights is not None else dict(DEFAULT_WEIGHTS)

    # KHR -> USD conversion only with explicit dated exchange rate
    conversion_meta = None
    if p.currency == "KHR":
        if p.exchange_rate is None:
            raise ValueError(
                "KHR screening requires an explicit dated exchange_rate (khr_per_usd, source, observed_on). "
                "សូមផ្តល់អត្រាប្តូរប្រាក់រៀលទៅដុល្លារសម្រាប់ការវិភាគ។"
            )
        rate = p.exchange_rate.khr_per_usd
        converted = {
            k: (getattr(p, k) / rate).quantize(D("0.01"), rounding=ROUND_DOWN)
            for k in FINANCIAL_FIELDS
            if k != "currency" and getattr(p, k) is not None
        }
        if p.emergency_reserve is not None:
            converted["emergency_reserve"] = (p.emergency_reserve / rate).quantize(
                D("0.01"), rounding=ROUND_CEILING
            )
        if (
            converted.get("emergency_reserve") is not None
            and converted.get("investment_budget") is not None
            and converted["emergency_reserve"] > converted["investment_budget"]
        ):
            raise ValueError("Converted emergency reserve exceeds converted investment budget.")
        conversion_meta = {
            "original_currency": "KHR",
            "exchange_rate": p.exchange_rate.model_dump(mode="json"),
        }
        p = p.model_copy(update=converted | {"currency": "USD", "exchange_rate": None})

    # Canonicalize preferences & exclusions
    prefs_canon = [canonical(v) for v in p.preferred_categories]
    interests_canon = [canonical(v) for v in p.interests]
    excluded_set = expand_exclusions(p.excluded_categories)
    p_clean = p.model_copy(
        update={
            "preferred_categories": prefs_canon,
            "interests": interests_canon,
            "excluded_categories": sorted(excluded_set),
        }
    )

    info = profile_summary(p_clean)
    user_skills = _normalize_user_skills(p_clean.skills)
    counts = mapped_evidence(p_clean.province, p_clean.district) if p_clean.province else {}
    reserve = p_clean.emergency_reserve if p_clean.emergency_reserve is not None else D(0)
    available_capital = (
        p_clean.investment_budget - reserve if p_clean.investment_budget is not None else None
    )
    zero_capital_scenario = available_capital == D(0)

    ranked_rows = []
    excluded_reasons: dict[str, list[str]] = {}

    for k, r in catalog.items():
        meta = CATEGORY_PROFILES[k]
        own = p_clean.premises == "own"
        rent = D(0) if own else D(str(r["monthly_rent"]))
        hard_failures: list[str] = []

        if p_clean.hours_per_week == 0 and (p_clean.employees is None or p_clean.employees == 0):
            hard_failures.append("no_operating_capacity")
        if k in excluded_set:
            hard_failures.append("excluded_by_user")
        if p_clean.currency != "USD" or p_clean.investment_budget is None:
            hard_failures.append("usd_budget_required")
        if p_clean.business_type == "ONLINE":
            hard_failures.append("physical_template_only")
        if p_clean.max_monthly_rent is not None and rent > p_clean.max_monthly_rent:
            hard_failures.append("exceeds_max_monthly_rent")
        if p_clean.available_space is not None and p_clean.available_space < r["minimum_space"]:
            hard_failures.append("below_minimum_space")

        if hard_failures:
            excluded_reasons[k] = hard_failures
            continue

        f = calculate(
            Finance(
                **{
                    a: r[a]
                    for a in Finance.model_fields
                    if a in r and a != "monthly_rent"
                },
                investment_budget=p_clean.investment_budget,
                emergency_reserve=reserve,
                monthly_rent=rent,
                working_capital_months=p_clean.working_capital_months,
            )
        )

        if f["funding_gap"] > 0 or available_capital is None or available_capital < D(str(f["total_required"])):
            excluded_reasons[k] = ["insufficient_available_capital"]
            continue

        # --- Multi-Factor Suitability Computation (No double counting, explicit None for unavailable) ---
        factor_scores: dict[str, float | None] = {}
        factor_notes: dict[str, str] = {}

        # 1. Financial feasibility (concave cushion curve)
        ff_val = _financial_feasibility_score(available_capital, D(str(f["total_required"])))
        factor_scores["financial_feasibility"] = ff_val
        factor_notes["financial_feasibility"] = (
            f"Available ${available_capital:,.2f} vs required ${f['total_required']:,.2f} "
            f"(remaining ${f['remaining_available_budget']:,.2f}, incl. {p_clean.working_capital_months}m working capital)."
        )

        # 2. Preferences
        all_prefs = set(prefs_canon + interests_canon)
        if all_prefs:
            pref_groups = {OSM[x] for x in all_prefs if x in OSM}
            if k in all_prefs:
                factor_scores["preferences"] = 1.0
                factor_notes["preferences"] = "Direct match with stated business preference."
            elif OSM.get(k) in pref_groups:
                factor_scores["preferences"] = 0.65
                factor_notes["preferences"] = f"Same broader sector ({OSM.get(k)}) as stated preference."
            else:
                factor_scores["preferences"] = 0.20
                factor_notes["preferences"] = "Outside stated preferred categories."
        else:
            factor_scores["preferences"] = None
            factor_notes["preferences"] = "Unavailable: no preferred categories stated."

        # 3. Skills
        if user_skills:
            biz_skills = set(meta["skills"])
            matched_skills = sorted(user_skills & biz_skills)
            if matched_skills:
                factor_scores["skills"] = round(min(1.0, 0.75 + 0.125 * len(matched_skills)), 4)
                factor_notes["skills"] = f"Matched user skills: {', '.join(matched_skills)}."
            else:
                factor_scores["skills"] = 0.25
                factor_notes["skills"] = f"No direct overlap with required skills ({', '.join(meta['skills'][:3])})."
        else:
            factor_scores["skills"] = None
            factor_notes["skills"] = "Unavailable: user skills not provided."

        # 4. Experience
        if p_clean.experience_years is not None:
            exp_val = _experience_score(
                p_clean.experience_years, meta["recommended_experience_years"], meta["complexity"]
            )
            factor_scores["experience"] = exp_val
            factor_notes["experience"] = (
                f"{p_clean.experience_years:g} yrs experience vs ~{meta['recommended_experience_years']:g} yrs recommended ({meta['complexity']} complexity)."
            )
        else:
            factor_scores["experience"] = None
            factor_notes["experience"] = "Unavailable: experience years not provided."

        # 5. Working hours & schedule
        wh_val = _working_hours_score(p_clean.hours_per_week, p_clean.schedule, meta)
        factor_scores["working_hours"] = wh_val
        factor_notes["working_hours"] = (
            f"Schedule compatibility vs ~{meta['min_hours_week']} hrs/wk baseline (part-time feasible: {meta['part_time_feasible']})."
            if wh_val is not None
            else "Unavailable: working hours and schedule not provided."
        )

        # 6. Business complexity
        cx_val = _complexity_score(p_clean, meta)
        factor_scores["business_complexity"] = cx_val
        factor_notes["business_complexity"] = (
            f"Business complexity tier: {meta['complexity']}."
            if cx_val is not None
            else "Unavailable: team size, complexity preference, and risk tolerance not provided."
        )

        # 7. Equipment & property ownership
        ep_val = _equipment_premises_score(p_clean, meta)
        factor_scores["equipment_premises"] = ep_val
        factor_notes["equipment_premises"] = (
            f"Premises={p_clean.premises or 'unspecified'}, equipment items={len(p_clean.equipment)}."
            if ep_val is not None
            else "Unavailable: premises ownership and existing equipment not provided."
        )

        # 8. Location compatibility
        loc_val = _location_compatibility_score(p_clean, meta)
        factor_scores["location_compatibility"] = loc_val
        factor_notes["location_compatibility"] = (
            f"Administrative context for {p_clean.province}"
            + (" (with site coordinates)." if p_clean.latitude is not None else " (province-level only; verify street site).")
            if loc_val is not None
            else "Unavailable: province not specified."
        )

        # 9. Market evidence (descriptive only, capped)
        me_val = _market_evidence_score(p_clean)
        factor_scores["market_evidence"] = me_val
        factor_notes["market_evidence"] = (
            "Economic Census 2022 establishment count available as neutral context only — customer demand is UNKNOWN."
            if me_val is not None
            else "Unavailable: province context not supplied."
        )

        # 10. Competition evidence (balanced curve, never treats 0 as great)
        comp_count = counts.get(k)
        ce_val, ce_note = _competition_evidence_score(comp_count, bool(p_clean.province))
        factor_scores["competition_evidence"] = ce_val
        factor_notes["competition_evidence"] = ce_note

        # 11. Financial sustainability
        fixed_dec = D(str(f["monthly_fixed_cost"]))
        spare_dec = available_capital - D(str(f["total_required"]))
        if info["disposable_income"] is not None and fixed_dec > 0:
            horizon = D(6 if p_clean.risk_tolerance == "LOW" else 3)
            sust_val = float(
                min(D(1), max(D(0), (spare_dec + D(str(info["disposable_income"]))) / (fixed_dec * horizon)))
            )
            factor_scores["financial_sustainability"] = round(sust_val, 4)
            factor_notes["financial_sustainability"] = (
                f"Household disposable income + spare capital vs {int(horizon)}m fixed costs."
            )
        else:
            factor_scores["financial_sustainability"] = None
            factor_notes["financial_sustainability"] = "Unavailable: household income/living expenses not provided."

        # Aggregate available factors transparently
        available_factors = [a for a, v in factor_scores.items() if v is not None]
        unavailable_factors = [a for a, v in factor_scores.items() if v is None]
        coverage_weight = sum(w[a] for a in available_factors)
        raw_weighted_sum = sum(w[a] * factor_scores[a] for a in available_factors)
        suitability_score = round(raw_weighted_sum * 100.0 / coverage_weight, 2) if coverage_weight > 0 else 0.0

        factor_contributions = {
            a: {
                "weight": w[a],
                "available": factor_scores[a] is not None,
                "raw_score": factor_scores[a],
                "effective_weight_pct": round(w[a] * 100.0 / coverage_weight, 2)
                if factor_scores[a] is not None and coverage_weight > 0
                else 0.0,
                "contribution_points": round(w[a] * factor_scores[a] * 100.0 / coverage_weight, 2)
                if factor_scores[a] is not None and coverage_weight > 0
                else 0.0,
                "explanation": factor_notes[a],
            }
            for a in w
        }

        # Honest Data Confidence (explicitly capped below HIGH because startup costs are SIMULATED)
        confidence_reasons = [
            "Startup and operating costs are SIMULATED USD templates (not verified local quotes).",
            "Customer demand and profitability are unobserved; score is NOT a success probability.",
        ]
        if p_clean.emergency_reserve is None:
            confidence_reasons.append("Emergency reserve not explicitly confirmed (modeled at $0).")
        if p_clean.latitude is None:
            confidence_reasons.append("Province-level context only (exact street site not verified).")
        if coverage_weight < 40:
            conf_level = "LOW"
        elif coverage_weight < 70:
            conf_level = "PRELIMINARY"
        else:
            conf_level = "MODERATE"
        # Cap numeric confidence at 65% while templates remain simulated
        conf_score = round(min(65.0, 20.0 + 0.45 * coverage_weight), 1)

        risk_list = v6_risks(p_clean, f, k)
        high_risks = [rk["category"] for rk in risk_list if rk["severity"] == "High"]

        reasons = [f"Meets hard capital eligibility (spare ${f['remaining_available_budget']:,.2f} after {p_clean.working_capital_months}m working capital)"]
        if factor_scores["preferences"] == 1.0:
            reasons.append("Matches stated business preference")
        if factor_scores["skills"] is not None and factor_scores["skills"] >= 0.75:
            reasons.append("Aligns with user skills")
        if p_clean.premises == "own":
            reasons.append("Owned premises eliminate simulated monthly rent")
        if factor_scores["working_hours"] is not None and factor_scores["working_hours"] >= 0.80:
            reasons.append("Compatible with stated working hours/schedule")

        advantages = list(reasons)
        disadvantages = []
        if f["remaining_available_budget"] < f["monthly_fixed_cost"]:
            disadvantages.append("Tight post-launch cash cushion (< 1 month of fixed expenses remaining).")
        if factor_scores["experience"] is not None and factor_scores["experience"] < 0.70:
            disadvantages.append(f"Owner experience is below typical ~{meta['recommended_experience_years']:g} yr recommendation.")
        if factor_scores["skills"] is not None and factor_scores["skills"] < 0.50:
            disadvantages.append(f"Limited direct overlap with core skills ({', '.join(meta['skills'][:3])}).")
        if p_clean.premises != "own":
            disadvantages.append("Requires ongoing monthly rent exposure (simulated).")
        if not disadvantages:
            disadvantages.append("Simulated cost template only; customer demand and real vendor quotes remain unverified.")

        ranked_rows.append(
            {
                "business_id": k,
                "recommendation_id": uuid.uuid4().hex,
                "business_name": r["business"],
                "business_name_km": km_names[k],
                "category": OSM[k],
                "engine": "6.6",
                "scoring_method": "deterministic_multifactor_rules",
                "evidence_status": "SIMULATED",
                "hard_eligibility": {
                    "eligible": True,
                    "reserve_protected": p_clean.emergency_reserve is not None,
                    "capital_sufficient": True,
                    "rules_checked": [
                        "capital_adequacy",
                        "reserve_protection",
                        "exclusions",
                        "business_type_compatibility",
                        "rent_limit",
                        "minimum_space",
                        "operating_capacity",
                    ],
                },
                "suitability_score": suitability_score,
                "financial_feasibility": {
                    "score_pct": round(ff_val * 100.0, 2),
                    "available_capital_usd": float(available_capital),
                    "total_required_usd": f["total_required"],
                    "remaining_capital_usd": f["remaining_available_budget"],
                    "income_goal_usd": float(p_clean.expected_monthly_income) if p_clean.expected_monthly_income is not None else None,
                    "note": factor_notes["financial_feasibility"],
                },
                "market_evidence": {
                    "score_pct": round(me_val * 100.0, 2) if me_val is not None else None,
                    "census_establishments": census().get(p_clean.province, {}).get("total_establishments") if p_clean.province else None,
                    "osm_mapped_peers": comp_count,
                    "demand_verified": False,
                    "note": ce_note,
                },
                "suitability_disclaimer": "Experimental multi-factor fit score (0–100). NOT a probability of business success or profitability.",
                "evidence_coverage": {
                    "coverage_pct": round(coverage_weight, 2),
                    "available_factors": available_factors,
                    "unavailable_factors": unavailable_factors,
                },
                "evidence_coverage_pct": round(coverage_weight, 2),
                "data_confidence": {
                    "level": conf_level,
                    "score_pct": conf_score,
                    "reasons": confidence_reasons,
                },
                "score_breakdown": factor_scores,
                "factor_contributions": factor_contributions,
                "financial": f,
                "risk_assessment": {
                    "high_risk_count": len(high_risks),
                    "high_risk_categories": high_risks,
                    "items": risk_list,
                },
                "advantages": advantages,
                "disadvantages": disadvantages,
                "skills_required": meta["skills"][:4],
                "complexity": meta["complexity"],
                "recorded_competition_osm": comp_count,
                "market_context_census_establishments": census().get(p_clean.province, {}).get("total_establishments")
                if p_clean.province
                else None,
                "reasons": reasons,
                "missing": sorted(set(unavailable_factors + info["missing"])),
                "citations": [
                    "V2 simulated USD catalog (illustrative costs only)",
                    "Economic Census 2022 (province establishments — descriptive context, not demand)",
                    "V4 OSM mapped features (administrative scope — separate from MoC registrations)",
                ],
            }
        )

    # Sort by suitability_score desc (or lowest required capital if cheap=True)
    ranked_rows.sort(
        key=lambda row: (
            0 if req.cheap else -row["suitability_score"],
            row["financial"]["total_required"],
            row["business_id"],
        )
    )

    if req.strategy == "diverse":
        seen_cats = set()
        primary, secondary = [], []
        for row in ranked_rows:
            if row["category"] not in seen_cats:
                primary.append(row)
                seen_cats.add(row["category"])
            else:
                secondary.append(row)
        ranked_rows = primary + secondary

    total_eligible = len(ranked_rows)
    selected = [dict(row, rank=i) for i, row in enumerate(ranked_rows[: req.top_n], 1)]

    # Note any preferred categories that lack startup cost templates
    for pref in prefs_canon:
        if pref not in catalog and pref not in excluded_reasons:
            excluded_reasons[pref] = [
                "missing_startup_cost_template"
                if any(t_row["id"] == pref for t_row in taxonomy)
                else "unsupported_category"
            ]

    discoverable = _match_discoverable_opportunities(p_clean, excluded_set)

    currency_clarification_required = p_clean.investment_budget is not None and p_clean.currency is None
    limitation_note = None
    if currency_clarification_required:
        limitation_note = (
            "Currency is missing for the supplied investment budget. Please specify USD ($) or KHR (៛ / រៀល) "
            "before screening so amounts are never misinterpreted. សូមបញ្ជាក់រូបិយប័ណ្ណ (USD ឬ KHR)។"
        )
    elif zero_capital_scenario:
        limitation_note = (
            "Available capital is $0 after protecting your emergency reserve. "
            "No physical business template is affordable; consider saving additional capital or using the Financial Assumption Builder for zero-capital service ideas."
        )
    elif len(selected) < req.top_n:
        limitation_note = (
            f"Only {len(selected)} eligible simulated business option(s) match your budget and constraints "
            f"out of {req.top_n} requested."
        )

    result = {
        "engine": "6.6",
        "scoring_method": "deterministic_multifactor_rules",
        "profitability_prediction_enabled": False,
        "province": p_clean.province,
        "strategy": req.strategy,
        "requested_count": req.top_n,
        "eligible_count": total_eligible,
        "returned_count": len(selected),
        "zero_available_capital": zero_capital_scenario,
        "currency_clarification_required": currency_clarification_required,
        "limitation_note": limitation_note,
        "weights_used": w,
        "recommendations": selected,
        "matching_discoverable_categories": discoverable,
        "excluded": excluded_reasons,
        "missing_profile_fields": info["missing"],
        "profile_summary": {
            "investment_budget": float(p_clean.investment_budget) if p_clean.investment_budget is not None else None,
            "emergency_reserve": float(reserve),
            "available_capital": float(available_capital) if available_capital is not None else None,
            "currency": p_clean.currency,
            "province": p_clean.province,
            "completeness_pct": info["completeness"],
        },
        "basis": "Experimental multi-factor deterministic fit over simulated USD templates. Not a business success probability.",
    }
    if conversion_meta:
        result.update(conversion_meta)
    return result
