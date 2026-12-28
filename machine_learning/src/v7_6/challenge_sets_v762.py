"""Phases 8, 11 & 12 (V7.6.2): Frozen Independent Challenge Sets (Created & Checksummed BEFORE Final Tuning).

Contains:
1. `build_150_conversation_challenge_cases_v762()`:
   - 150 genuinely new, linguistically varied challenging conversational cases:
     * 30 financial range & reserve cases
     * 25 negation & exclusion cases
     * 20 financial calculation cases
     * 20 skill & equipment cases
     * 20 profile correction cases
     * 15 ambiguous context cases
     * 10 geographic correction cases
     * 10 insufficient-evidence cases
   - Zero overlap with the 734 V7.6.1 cases; deterministic SHA-256 frozen checksum.
2. `build_60_rag_challenge_queries_v762()`:
   - 60 genuinely new bilingual RAG queries (45 answerable + 15 out-of-scope abstention)
     with independent catalog-derived Document-ID relevance grades (0–3), frozen BEFORE tuning `rag_v76.py`.
3. `build_20_stress_multi_turn_scenarios_v762()`:
   - 20 genuinely new challenging multi-turn scenarios (combined with the 80 V7.6.1 scenarios = 100 distinct scenarios),
     including 22+ turn stress conversations, frequent corrections, multiple exclusions, repeated location switches,
     language switching, equipment ownership transitions, financial calculation chains, and concurrent isolation.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from src.v7_5.catalog import build_v75_opportunities
from src.v7_6.rag_v76 import _build_structured_kb


def _row(
    cid: str,
    cat: str,
    lang: str,
    msg: str,
    intent: str,
    *,
    budget: float | None = None,
    budget_min: float | None = None,
    budget_max: float | None = None,
    qualifier: str | None = None,
    reserve: float | None = None,
    reserve_pct: float | None = None,
    avail_min: float | None = None,
    avail_max: float | None = None,
    currency: str | None = None,
    province: str | None = None,
    excl: list[str] | None = None,
    pref: list[str] | None = None,
    skills: list[str] | None = None,
    lacked_skills: list[str] | None = None,
    eq: list[str] | None = None,
    unav_eq: list[str] | None = None,
    clarify_needed: bool = False,
    notes: str = "",
) -> dict[str, Any]:
    return {
        "case_id": cid,
        "group": "v762_frozen_challenge",
        "category": cat,
        "language": lang,
        "message": msg,
        "expected_intent": intent,
        "expected_budget": "" if budget is None else budget,
        "expected_budget_min": "" if budget_min is None else budget_min,
        "expected_budget_max": "" if budget_max is None else budget_max,
        "expected_qualifier": qualifier or "",
        "expected_reserve": "" if reserve is None else reserve,
        "expected_reserve_pct": "" if reserve_pct is None else reserve_pct,
        "expected_avail_min": "" if avail_min is None else avail_min,
        "expected_avail_max": "" if avail_max is None else avail_max,
        "expected_currency": currency or "",
        "expected_province": province or "",
        "expected_excluded": "|".join(excl or []),
        "expected_preferred": "|".join(pref or []),
        "expected_skills": "|".join(skills or []),
        "expected_lacked_skills": "|".join(lacked_skills or []),
        "expected_equipment": "|".join(eq or []),
        "expected_unav_equipment": "|".join(unav_eq or []),
        "clarification_expected": clarify_needed,
        "notes": notes,
    }


def build_150_conversation_challenge_cases_v762() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build 150 genuinely new, structurally distinct challenging conversational cases (frozen before tuning)."""
    cases: list[dict[str, Any]] = []

    # --- A. 30 Financial Range & Reserve Cases ---
    fin_range_30 = [
        _row("CH_FR_01", "financial_range_reserve", "en", "I have between $650 and $950, keep $100 in reserve.", "RESERVE_UPDATE", budget=650.0, budget_min=650.0, budget_max=950.0, qualifier="range", reserve=100.0, avail_min=550.0, avail_max=850.0, currency="USD"),
        _row("CH_FR_02", "financial_range_reserve", "km", "ខ្ញុំមានចន្លោះ ៥០០ និង ៨០០ ដុល្លារ ហើយទុកបម្រុង ១០០ ដុល្លារ។", "RESERVE_UPDATE", budget=500.0, budget_min=500.0, budget_max=800.0, qualifier="range", reserve=100.0, avail_min=400.0, avail_max=700.0, currency="USD"),
        _row("CH_FR_03", "financial_range_reserve", "km", "ខ្ញុំមានពី ១០០០ ទៅ ២០០០ ដុល្លារ ប៉ុន្តែចង់ទុក ៣០០ ដុល្លារ។", "RESERVE_UPDATE", budget=1000.0, budget_min=1000.0, budget_max=2000.0, qualifier="range", reserve=300.0, avail_min=700.0, avail_max=1700.0, currency="USD"),
        _row("CH_FR_04", "financial_range_reserve", "km", "ខ្ញុំមាន ៣០០០ ដុល្លារ ទុកបម្រុង ៥០០ ហើយទិញកុំព្យូទ័រអស់ ៨០០។", "FINANCIAL_CALCULATION", budget=3000.0, reserve=500.0, currency="USD", notes="remaining_capital=1700"),
        _row("CH_FR_05", "financial_range_reserve", "km", "ខ្ញុំមាន ២លាន ៥សែនរៀល ចង់ទុកបម្រុង ៥សែនរៀល។", "RESERVE_UPDATE", budget=2500000.0, reserve=500000.0, currency="KHR"),
        _row("CH_FR_06", "financial_range_reserve", "km", "ខ្ញុំមានប្រហែល ១៥០០ ដុល្លារ។", "BUDGET_UPDATE", budget=1500.0, qualifier="approximate", currency="USD"),
        _row("CH_FR_07", "financial_range_reserve", "km", "ខ្ញុំមានមិនលើសពី ២០០០ ដុល្លារ។", "BUDGET_UPDATE", budget=2000.0, budget_max=2000.0, qualifier="max_cap", currency="USD"),
        _row("CH_FR_08", "financial_range_reserve", "km", "ខ្ញុំមានយ៉ាងតិច ៥០០ ដុល្លារ។", "BUDGET_UPDATE", budget=500.0, budget_min=500.0, qualifier="min_floor", currency="USD"),
        _row("CH_FR_09", "financial_range_reserve", "km", "ខ្ញុំចង់ទុកប្រាក់បម្រុង ២០ ភាគរយ។", "RESERVE_UPDATE", reserve_pct=20.0),
        _row("CH_FR_10", "financial_range_reserve", "en", "I have $3,000 and want to reserve 20%.", "RESERVE_UPDATE", budget=3000.0, reserve=600.0, reserve_pct=20.0, currency="USD"),
        _row("CH_FR_11", "financial_range_reserve", "en", "My total budget is $2,000, including a $500 emergency reserve.", "RESERVE_UPDATE", budget=2000.0, reserve=500.0, avail_min=1500.0, currency="USD"),
        _row("CH_FR_12", "financial_range_reserve", "en", "I have $2,000 available after saving $500.", "RESERVE_UPDATE", budget=2500.0, reserve=500.0, avail_min=2000.0, currency="USD", notes="net_already_after_reserve"),
        _row("CH_FR_13", "financial_range_reserve", "en", "I have $500 now and might receive another $1,000 next month.", "BUDGET_UPDATE", budget=500.0, currency="USD", notes="future_capital=1000"),
        _row("CH_FR_14", "financial_range_reserve", "en", "My monthly rent is $200 and I have $3,000 to start.", "BUDGET_UPDATE", budget=3000.0, currency="USD", notes="monthly_rent=200"),
        _row("CH_FR_15", "financial_range_reserve", "en", "My business earns $50 per day, but I only have $1,000 for investment.", "BUDGET_UPDATE", budget=1000.0, currency="USD", notes="daily_revenue=50"),
        _row("CH_FR_16", "financial_range_reserve", "en", "Savings sit somewhere from $1,200 to $1,800, with $250 kept untouched for emergencies.", "RESERVE_UPDATE", budget=1200.0, budget_min=1200.0, budget_max=1800.0, qualifier="range", reserve=250.0, avail_min=950.0, avail_max=1550.0, currency="USD"),
        _row("CH_FR_17", "financial_range_reserve", "km", "ទុនវិនិយោគរបស់ខ្ញុំប្រមាណ ៤លាន ទៅ ៦លានរៀល ដោយទុកបម្រុង ១លានរៀល។", "RESERVE_UPDATE", budget=4000000.0, budget_min=4000000.0, budget_max=6000000.0, qualifier="range", reserve=1000000.0, avail_min=3000000.0, avail_max=5000000.0, currency="KHR"),
        _row("CH_FR_18", "financial_range_reserve", "en", "We can put in $4,000 total, holding back 15% as a safety buffer.", "RESERVE_UPDATE", budget=4000.0, reserve=600.0, reserve_pct=15.0, currency="USD"),
        _row("CH_FR_19", "financial_range_reserve", "mixed", "Budget របស់ខ្ញុំ 800–1200 USD ហើយ save $150 emergency reserve.", "RESERVE_UPDATE", budget=800.0, budget_min=800.0, budget_max=1200.0, qualifier="range", reserve=150.0, avail_min=650.0, avail_max=1050.0, currency="USD"),
        _row("CH_FR_20", "financial_range_reserve", "km", "ខ្ញុំមានប្រាក់ចំនួន ៥០០០ ដុល្លារ ហើយចង់រក្សាទុក ១០ ភាគរយសម្រាប់គ្រាអាសន្ន។", "RESERVE_UPDATE", budget=5000.0, reserve=500.0, reserve_pct=10.0, currency="USD"),
        _row("CH_FR_21", "financial_range_reserve", "en", "After putting $400 into my emergency fund, I still have $1,600 free to invest.", "RESERVE_UPDATE", budget=2000.0, reserve=400.0, avail_min=1600.0, currency="USD", notes="net_already_after_reserve"),
        _row("CH_FR_22", "financial_range_reserve", "en", "My absolute ceiling is $750 USD and I refuse to spend beyond that.", "BUDGET_UPDATE", budget=750.0, budget_max=750.0, qualifier="max_cap", currency="USD"),
        _row("CH_FR_23", "financial_range_reserve", "km", "យ៉ាងហោចណាស់ខ្ញុំអាចរៀបចំបាន ២៥០០ ដុល្លារ សម្រាប់ចាប់ផ្តើមអាជីវកម្ម។", "BUDGET_UPDATE", budget=2500.0, budget_min=2500.0, qualifier="min_floor", currency="USD"),
        _row("CH_FR_24", "financial_range_reserve", "en", "Roughly $2.5k is what I have gathered so far, reserving $300 aside.", "RESERVE_UPDATE", budget=2500.0, qualifier="approximate", reserve=300.0, currency="USD"),
        _row("CH_FR_25", "financial_range_reserve", "km", "ខ្ញុំសល់លុយប្រើផ្ទាល់ ១២០០ ដុល្លារ ក្រោយដកប្រាក់បម្រុង ៣០០ ដុល្លាររួចហើយ។", "RESERVE_UPDATE", budget=1500.0, reserve=300.0, avail_min=1200.0, currency="USD", notes="net_already_after_reserve"),
        _row("CH_FR_26", "financial_range_reserve", "en", "Currently holding $900, and my brother may contribute $600 later this year.", "BUDGET_UPDATE", budget=900.0, currency="USD", notes="future_capital=600"),
        _row("CH_FR_27", "financial_range_reserve", "en", "Starting capital ranges between $300 and $600; keep $400 emergency reserve.", "RESERVE_UPDATE", budget=300.0, budget_min=300.0, budget_max=600.0, qualifier="range", reserve=400.0, currency="USD", notes="reserve_exceeds_lower_bound"),
        _row("CH_FR_28", "financial_range_reserve", "km", "ខ្ញុំមាន ១លាន ២សែនរៀល ទុកបម្រុង ២សែនរៀល នៅខេត្តកំពត។", "RESERVE_UPDATE", budget=1200000.0, reserve=200000.0, currency="KHR", province="Kampot"),
        _row("CH_FR_29", "financial_range_reserve", "en", "Shop rent costs $350 monthly while my startup cash is $4,500 with $500 emergency buffer.", "RESERVE_UPDATE", budget=4500.0, reserve=500.0, currency="USD", notes="monthly_rent=350"),
        _row("CH_FR_30", "financial_range_reserve", "mixed", "ខ្ញុំមាន $1.8k–$2.4k តែត្រូវទុក 25% ជា emergency reserve។", "RESERVE_UPDATE", budget=1800.0, budget_min=1800.0, budget_max=2400.0, qualifier="range", reserve=450.0, reserve_pct=25.0, currency="USD"),
    ]
    cases.extend(fin_range_30)

    # --- B. 25 Negation & Exclusion Cases ---
    neg_25 = [
        _row("CH_NG_01", "negation_exclusion", "en", "I never want to run a bar or nightlife venue.", "BUSINESS_EXCLUSION", excl=["bar"]),
        _row("CH_NG_02", "negation_exclusion", "en", "I don't want a coffee shop, but I like IT services.", "BUSINESS_EXCLUSION", excl=["cafe"], pref=["it_support_service"]),
        _row("CH_NG_03", "negation_exclusion", "en", "I want to sell online, but not clothes.", "BUSINESS_EXCLUSION", excl=["clothes"]),
        _row("CH_NG_04", "negation_exclusion", "en", "I refuse to operate a restaurant or food stall.", "BUSINESS_EXCLUSION", excl=["restaurant", "fast_food"]),
        _row("CH_NG_05", "negation_exclusion", "en", "I am not interested in beauty salon work.", "BUSINESS_EXCLUSION", excl=["beauty_salon"]),
        _row("CH_NG_06", "negation_exclusion", "en", "I would rather avoid running a hotel or guesthouse.", "BUSINESS_EXCLUSION", excl=["hotel", "guest_house"]),
        _row("CH_NG_07", "negation_exclusion", "en", "Anything except coffee shops please.", "BUSINESS_EXCLUSION", excl=["cafe"]),
        _row("CH_NG_08", "negation_exclusion", "en", "Exclude pharmacy and clinic from my options.", "BUSINESS_EXCLUSION", excl=["pharmacy", "clinic"]),
        _row("CH_NG_09", "negation_exclusion", "en", "No coffee shops for me.", "BUSINESS_EXCLUSION", excl=["cafe"]),
        _row("CH_NG_10", "negation_exclusion", "en", "I don't like laundry businesses.", "BUSINESS_EXCLUSION", excl=["laundry_service"]),
        _row("CH_NG_11", "negation_exclusion", "en", "I cannot operate a car repair garage.", "BUSINESS_EXCLUSION", excl=["car_repair"]),
        _row("CH_NG_12", "negation_exclusion", "en", "I am no longer interested in selling clothes.", "BUSINESS_EXCLUSION", excl=["clothes"]),
        _row("CH_NG_13", "negation_exclusion", "km", "ខ្ញុំមិនចង់លក់កាហ្វេទេ", "BUSINESS_EXCLUSION", excl=["cafe"]),
        _row("CH_NG_14", "negation_exclusion", "km", "ខ្ញុំមិនចង់បើកបារទេ", "BUSINESS_EXCLUSION", excl=["bar"]),
        _row("CH_NG_15", "negation_exclusion", "km", "ខ្ញុំមិនចង់បើកភោជនីយដ្ឋានទេ", "BUSINESS_EXCLUSION", excl=["restaurant"]),
        _row("CH_NG_16", "negation_exclusion", "km", "កុំបង្ហាញអាជីវកម្មលក់សម្លៀកបំពាក់", "BUSINESS_EXCLUSION", excl=["clothes"]),
        _row("CH_NG_17", "negation_exclusion", "km", "ខ្ញុំចង់ធ្វើអ្វីក៏បាន លើកលែងតែលក់កាហ្វេ", "BUSINESS_EXCLUSION", excl=["cafe"]),
        _row("CH_NG_18", "negation_exclusion", "km", "ខ្ញុំមិនចង់លក់អាហារទេ តែចង់លក់សម្លៀកបំពាក់។", "BUSINESS_EXCLUSION", excl=["restaurant"], pref=["clothes"]),
        _row("CH_NG_19", "negation_exclusion", "mixed", "ខ្ញុំចង់ធ្វើ IT ប៉ុន្តែមិនចង់ជួសជុលទូរស័ព្ទទេ។", "BUSINESS_EXCLUSION", excl=["phone_repair_service"], skills=["it"]),
        _row("CH_NG_20", "negation_exclusion", "km", "ខ្ញុំលែងចង់បើកហាងសាឡនហើយ", "BUSINESS_EXCLUSION", excl=["beauty_salon"]),
        _row("CH_NG_21", "negation_exclusion", "km", "ខ្ញុំមិនចូលចិត្តអាជីវកម្មបោកអ៊ុតទេ", "BUSINESS_EXCLUSION", excl=["laundry_service"]),
        _row("CH_NG_22", "negation_exclusion", "km", "ខ្ញុំមិនចង់ខ្ចីបុលប្រាក់ពីធនាគារ ឬនរណាម្នាក់ទេ។", "PROFILE_UPDATE"),
        _row("CH_NG_23", "negation_exclusion", "en", "Please skip convenience stores and bars, I prefer graphic design instead.", "BUSINESS_EXCLUSION", excl=["convenience", "bar"], pref=["graphic_design_service"]),
        _row("CH_NG_24", "negation_exclusion", "mixed", "No bar ឬ restaurant ទេ ប៉ុន្តែខ្ញុំចូលចិត្ត delivery service។", "BUSINESS_EXCLUSION", excl=["bar", "restaurant"], pref=["delivery"]),
        _row("CH_NG_25", "negation_exclusion", "km", "ជៀសវាងអាជីវកម្មកសិកម្ម និងហាងលក់ចាប់ហួយ ខ្ញុំចង់បង្រៀនអនឡាញ។", "BUSINESS_EXCLUSION", excl=["agriculture", "convenience"], pref=["online_tutoring_service"]),
    ]
    cases.extend(neg_25)

    # --- C. 20 Financial Calculation Cases ---
    fin_calc_20 = [
        _row("CH_FC_01", "financial_calculation", "en", "I sell 100 products per day. Each product sells for $1. I operate 26 days per month. What is my monthly revenue?", "FINANCIAL_CALCULATION", currency="USD", notes="rev=2600"),
        _row("CH_FC_02", "financial_calculation", "en", "Suppose I serve 45 lattes daily priced at $2.50 per cup across 26 days—what is gross monthly revenue?", "FINANCIAL_CALCULATION", currency="USD", notes="rev=2925"),
        _row("CH_FC_03", "financial_calculation", "km", "ខ្ញុំលក់កាហ្វេមួយកែវ ៥០០០ រៀល ក្នុងមួយថ្ងៃលក់បាន ៥០ កែវ មួយខែលក់ ២៦ ថ្ងៃ។", "FINANCIAL_CALCULATION", currency="KHR", notes="rev=6500000"),
        _row("CH_FC_04", "financial_calculation", "en", "I sell coffee at 5,000 KHR per cup, 50 cups/day, 26 days/month, production cost is 3,000 KHR per cup, and fixed costs are 1,000,000 KHR.", "FINANCIAL_CALCULATION", currency="KHR", notes="rev=6500000,var=3900000,gross=2600000,net=1600000"),
        _row("CH_FC_05", "financial_calculation", "km", "លក់តែគុជមួយកែវ ៦០០០ រៀល ថ្លៃដើមមួយកែវ ២៥០០ រៀល លក់បាន ៤០ កែវក្នុងមួយថ្ងៃ ២៦ ថ្ងៃ និងចំណាយថេរ ១២០០០០០ រៀល។", "FINANCIAL_CALCULATION", currency="KHR", notes="rev=6240000,var=2600000,net=2440000"),
        _row("CH_FC_06", "financial_calculation", "en", "My shop moves 30 bowls daily at $3.50 each for 28 days a month; unit ingredient cost is $1.50 and monthly rent plus bills total $900.", "FINANCIAL_CALCULATION", currency="USD", notes="rev=2940,var=1260,net=780"),
        _row("CH_FC_07", "financial_calculation", "km", "បើលក់អាវមួយ ១០ ដុល្លារ មួយថ្ងៃលក់បាន ១២ អាវ ២៥ ថ្ងៃក្នុងមួយខែ តើចំណូលសរុបប៉ុន្មាន?", "FINANCIAL_CALCULATION", currency="USD", notes="rev=3000"),
        _row("CH_FC_08", "financial_calculation", "en", "Selling 25 handmade snacks daily at 4,000 KHR each across 24 operating days—what is gross monthly sales?", "FINANCIAL_CALCULATION", currency="KHR", notes="rev=2400000"),
        _row("CH_FC_09", "financial_calculation", "km", "ដើមទុន ៤០០០ ដុល្លារ ទុកបម្រុង ៨០០ ដុល្លារ ទិញម៉ាស៊ីនកាហ្វេអស់ ១២០០ ដុល្លារ នៅសល់ដើមទុនប៉ុន្មាន?", "FINANCIAL_CALCULATION", budget=4000.0, reserve=800.0, currency="USD", notes="remaining=2000"),
        _row("CH_FC_10", "financial_calculation", "en", "Calculate break-even sales if monthly fixed expenses are $800, selling price is $4, and unit cost is $1.50.", "BREAK_EVEN", currency="USD"),
        _row("CH_FC_11", "financial_calculation", "en", "How many months is the payback period for a cafe if net operating profit is positive?", "PAYBACK_PERIOD"),
        _row("CH_FC_12", "financial_calculation", "km", "បើហាងគ្មានចំណូលលក់សោះ តើសាច់ប្រាក់បង្វិលទ្រាំទ្របានប៉ុន្មានខែ?", "CASH_FLOW"),
        _row("CH_FC_13", "financial_calculation", "en", "What happens to operating profit if rent climbs by 25%?", "FINANCIAL_WHAT_IF"),
        _row("CH_FC_14", "financial_calculation", "km", "ចុះបើការលក់ថយចុះ ៣០ ភាគរយ តើចំណេញប្រែប្រួលយ៉ាងណា?", "FINANCIAL_WHAT_IF"),
        _row("CH_FC_15", "financial_calculation", "en", "Explain ROI for a small service business.", "ROI_EXPLANATION"),
        _row("CH_FC_16", "financial_calculation", "mixed", "លក់ 80 items per day តម្លៃ $2.00 ក្នុងមួយមុខ ២៦ ថ្ងៃ/ខែ តើ monthly revenue ប៉ុន្មាន?", "FINANCIAL_CALCULATION", currency="USD", notes="rev=4160"),
        _row("CH_FC_17", "financial_calculation", "km", "ចំណូលលក់ ១៥ លានរៀល ដកថ្លៃទំនិញ ៩ លានរៀល និងថ្លៃជួល ២ លានរៀល តើគណនាប្រាក់ចំណេញយ៉ាងណា?", "FINANCIAL_CALCULATION", currency="KHR"),
        _row("CH_FC_18", "financial_calculation", "en", "I sell 60 drinks a day at $1.25 per drink for 30 days, with $0.50 cost per drink.", "FINANCIAL_CALCULATION", currency="USD", notes="rev=2250,var=900,gross=1350"),
        _row("CH_FC_19", "financial_calculation", "km", "បើខ្ញុំបន្ថែមចំណាយផ្សព្វផ្សាយ ១៥០ ដុល្លារក្នុងមួយខែ តើប៉ះពាល់អ្វីខ្លះ?", "FINANCIAL_WHAT_IF", currency="USD"),
        _row("CH_FC_20", "financial_calculation", "en", "With 15 daily tutoring hours at $8 per hour for 20 days per month, what is monthly revenue?", "FINANCIAL_CALCULATION", currency="USD", notes="rev=2400"),
    ]
    cases.extend(fin_calc_20)

    # --- D. 20 Skill & Equipment Cases ---
    sk_eq_20 = [
        _row("CH_SE_01", "skill_equipment", "km", "ខ្ញុំមានកុំព្យូទ័រយួរដៃមួយ", "PROFILE_UPDATE", eq=["laptop"]),
        _row("CH_SE_02", "skill_equipment", "mixed", "ខ្ញុំមាន Laptop ស្រាប់", "PROFILE_UPDATE", eq=["laptop"]),
        _row("CH_SE_03", "skill_equipment", "km", "ខ្ញុំចេះជួសជុលម៉ូតូ", "SKILL_UPDATE", skills=["mechanic"]),
        _row("CH_SE_04", "skill_equipment", "km", "ខ្ញុំធ្លាប់ធ្វើជាជាងម៉ាស៊ីន", "SKILL_UPDATE", skills=["mechanic"]),
        _row("CH_SE_05", "skill_equipment", "km", "ខ្ញុំមានឧបករណ៍ជួសជុលរួចហើយ", "PROFILE_UPDATE", eq=["repair tools"]),
        _row("CH_SE_06", "skill_equipment", "km", "ខ្ញុំចេះកាត់តវីដេអូ តែខ្ញុំមិនមានកាមេរ៉ាទេ", "SKILL_UPDATE", skills=["video editing"], unav_eq=["camera"]),
        _row("CH_SE_07", "skill_equipment", "en", "I know motorcycle maintenance and own a motorbike.", "SKILL_UPDATE", skills=["mechanic"], eq=["motorbike"]),
        _row("CH_SE_08", "skill_equipment", "mixed", "ខ្ញុំចេះdigital marketing ហើយមានlaptopស្រាប់", "SKILL_UPDATE", skills=["marketing"], eq=["laptop"]),
        _row("CH_SE_09", "skill_equipment", "en", "I can do computer repair, network configuration, and IT support.", "SKILL_UPDATE", skills=["computer repair", "network configuration", "it"]),
        _row("CH_SE_10", "skill_equipment", "en", "I have a desktop computer, printer, and fast internet connection at home.", "PROFILE_UPDATE", eq=["desktop computer", "printer", "internet"]),
        _row("CH_SE_11", "skill_equipment", "km", "ខ្ញុំចេះដុតនំ និងធ្វើម្ហូប ហើយមានទូទឹកកក និងផ្ទះបាយស្រាប់។", "SKILL_UPDATE", skills=["baking", "cooking"], eq=["refrigerator", "kitchen"]),
        _row("CH_SE_12", "skill_equipment", "en", "I am experienced in electrical installation and mechanical maintenance.", "SKILL_UPDATE", skills=["electrical installation", "mechanic"]),
        _row("CH_SE_13", "skill_equipment", "km", "ខ្ញុំមានជំនាញគណនេយ្យ ការលក់ និងការគ្រប់គ្រង។", "SKILL_UPDATE", skills=["accounting", "sales", "management"]),
        _row("CH_SE_14", "skill_equipment", "en", "I own a car and a smartphone, and I handle logistics and customer service.", "SKILL_UPDATE", skills=["logistics", "customer service"], eq=["car", "smartphone"]),
        _row("CH_SE_15", "skill_equipment", "en", "I borrowed my cousin's camera temporarily, so I do not own one.", "PROFILE_UPDATE", unav_eq=["camera"], notes="borrowed_not_owned"),
        _row("CH_SE_16", "skill_equipment", "en", "I plan to buy a sewing machine out of my budget later.", "PROFILE_UPDATE", notes="planned_purchase_not_owned"),
        _row("CH_SE_17", "skill_equipment", "km", "ខ្ញុំមានហាងស្រាប់ និងដីកសិកម្ម តែមិនចេះធ្វើម្ហូបទេ។", "SKILL_UPDATE", eq=["existing shop", "land"], lacked_skills=["cooking"]),
        _row("CH_SE_18", "skill_equipment", "en", "Skilled in photography and graphic design, with my own camera and laptop.", "SKILL_UPDATE", skills=["photography", "graphic design"], eq=["camera", "laptop"]),
        _row("CH_SE_19", "skill_equipment", "km", "ខ្ញុំចេះសរសេរកម្មវិធី software និងបង្រៀន មានម៉ាស៊ីនព្រីនធ័រ និងអ៊ីនធឺណិត។", "SKILL_UPDATE", skills=["it", "tutoring"], eq=["printer", "internet"]),
        _row("CH_SE_20", "skill_equipment", "en", "I own professional kitchen equipment, though I do not know how to cook.", "SKILL_UPDATE", eq=["kitchen"], lacked_skills=["cooking"]),
    ]
    cases.extend(sk_eq_20)

    # --- E. 20 Profile Correction Cases ---
    corr_20 = [
        _row("CH_CR_01", "profile_correction", "km", "ខ្ញុំសរសេរខុស មិនមែន ៣០០០ ដុល្លារទេ គឺ ១៨០០ ដុល្លារ។", "CORRECTION", budget=1800.0, currency="USD"),
        _row("CH_CR_02", "profile_correction", "en", "Actually my budget is $2,200, not $4,000.", "CORRECTION", budget=2200.0, currency="USD"),
        _row("CH_CR_03", "profile_correction", "km", "សូមកែប្រាក់បម្រុងពី ៥០០ ដុល្លារ ទៅ ២៥០ ដុល្លារវិញ។", "CORRECTION", reserve=250.0, currency="USD"),
        _row("CH_CR_04", "profile_correction", "en", "Correction: keep $350 in reserve instead of $100.", "CORRECTION", reserve=350.0, currency="USD"),
        _row("CH_CR_05", "profile_correction", "en", "Sorry I changed my mind, I am open to a coffee shop again.", "CORRECTION", pref=["cafe"]),
        _row("CH_CR_06", "profile_correction", "km", "តាមពិតខ្ញុំអាចបើកហាងកាហ្វេបានវិញហើយ កុំដកចេញអី។", "CORRECTION", pref=["cafe"]),
        _row("CH_CR_07", "profile_correction", "en", "Update my hours: I can work 45 hours per week now, not part-time.", "CORRECTION"),
        _row("CH_CR_08", "profile_correction", "km", "កែសម្រួលទីតាំង៖ ខ្ញុំមានផ្ទះផ្ទាល់ខ្លួនស្រាប់ មិនចាំបាច់ជួលទេ។", "CORRECTION"),
        _row("CH_CR_09", "profile_correction", "en", "Wait, I meant I do NOT own a motorbike anymore—I sold it.", "CORRECTION", unav_eq=["motorbike"]),
        _row("CH_CR_10", "profile_correction", "km", "តាមពិតខ្ញុំមិនមែនមាន ៥០០០ ដុល្លារទេ មានតែ ៩០០ ដុល្លារ។", "CORRECTION", budget=900.0, currency="USD"),
        _row("CH_CR_11", "profile_correction", "mixed", "Sorry, change my budget ទៅ $1,500 USD វិញផង។", "CORRECTION", budget=1500.0, currency="USD"),
        _row("CH_CR_12", "profile_correction", "en", "Actually I do have a laptop now, please include it.", "CORRECTION", eq=["laptop"]),
        _row("CH_CR_13", "profile_correction", "km", "កែដើមទុនពី ២លានរៀល ទៅ ៥លានរៀលវិញ។", "CORRECTION", budget=5000000.0, currency="KHR"),
        _row("CH_CR_14", "profile_correction", "en", "My mistake, I want low risk tolerance instead of high risk.", "CORRECTION"),
        _row("CH_CR_15", "profile_correction", "km", "សូមកែប្រែ៖ ខ្ញុំចេះជួសជុលកុំព្យូទ័រដែរ។", "CORRECTION", skills=["computer repair"]),
        _row("CH_CR_16", "profile_correction", "en", "Not $800, I actually have $1,250 ready to invest.", "CORRECTION", budget=1250.0, currency="USD"),
        _row("CH_CR_17", "profile_correction", "km", "មិនមែន ២០០ ដុល្លារទេ ប្រាក់បម្រុងរបស់ខ្ញុំគឺ ៤០០ ដុល្លារ។", "CORRECTION", reserve=400.0, currency="USD"),
        _row("CH_CR_18", "profile_correction", "en", "Please remove clothing shop from my excluded list, I want to reconsider it.", "CORRECTION", pref=["clothes"]),
        _row("CH_CR_19", "profile_correction", "mixed", "Actually ខ្ញុំចង់ប្តូរទៅធ្វើអនឡាញសុទ្ធវិញ។", "CORRECTION"),
        _row("CH_CR_20", "profile_correction", "km", "សុំទោស ខ្ញុំវាយច្រឡំ ដើមទុនពិតគឺ ៣៥០០ ដុល្លារ។", "CORRECTION", budget=3500.0, currency="USD"),
    ]
    cases.extend(corr_20)

    # --- F. 15 Ambiguous Context Cases ---
    amb_15 = [
        _row("CH_AM_01", "ambiguous_context", "en", "I have 5000 in Phnom Penh, what should I open?", "BUSINESS_RECOMMENDATION", budget=5000.0, province="Phnom Penh", clarify_needed=True),
        _row("CH_AM_02", "ambiguous_context", "km", "ខ្ញុំមាន ៣០០០ នៅកំពត គួររកស៊ីអ្វី?", "BUSINESS_RECOMMENDATION", budget=3000.0, province="Kampot", clarify_needed=True),
        _row("CH_AM_03", "ambiguous_context", "en", "I sell 100 products per day. Each product costs $1. I operate 26 days per month.", "FINANCIAL_CALCULATION", currency="USD", clarify_needed=True, notes="ambiguous_costs_1_price_vs_cogs"),
        _row("CH_AM_04", "ambiguous_context", "mixed", "ខ្ញុំមាន $1000 ហើយទុកបម្រុង 500000 រៀល។", "RESERVE_UPDATE", clarify_needed=True, notes="mixed_usd_khr_clarification"),
        _row("CH_AM_05", "ambiguous_context", "en", "Maybe 500 or 2000000, not sure which currency yet.", "BUDGET_UPDATE", clarify_needed=True),
        _row("CH_AM_06", "ambiguous_context", "km", "បើប្តូរមកធ្វើការពីផ្ទះជំនួសការជួលហាងវិញ?", "FINANCIAL_WHAT_IF"),
        _row("CH_AM_07", "ambiguous_context", "en", "What about Kampot instead?", "CONTEXTUAL_FOLLOW_UP", province="Kampot"),
        _row("CH_AM_08", "ambiguous_context", "km", "មួយណាល្អជាង?", "BUSINESS_COMPARISON"),
        _row("CH_AM_09", "ambiguous_context", "en", "Tell me more about option 2.", "BUSINESS_DETAILS"),
        _row("CH_AM_10", "ambiguous_context", "km", "ហេតុអ្វីជម្រើសទី១ ទទួលបានចំណាត់ថ្នាក់ល្អជាងគេ?", "EXPLAIN_RECOMMENDATION"),
        _row("CH_AM_11", "ambiguous_context", "en", "Can I start something with just 150?", "BUSINESS_RECOMMENDATION", budget=150.0, clarify_needed=True),
        _row("CH_AM_12", "ambiguous_context", "km", "ខ្ញុំមានចន្លោះ ៥០០ និង ១០០០ នៅសៀមរាប។", "BUDGET_UPDATE", budget=500.0, budget_min=500.0, budget_max=1000.0, qualifier="range", province="Siem Reap", clarify_needed=True),
        _row("CH_AM_13", "ambiguous_context", "en", "Keep $700 in reserve out of my $500 to $900 budget.", "RESERVE_UPDATE", budget=500.0, budget_min=500.0, budget_max=900.0, qualifier="range", reserve=700.0, currency="USD", clarify_needed=True),
        _row("CH_AM_14", "ambiguous_context", "km", "តើមួយណាមានហានិភ័យតិចជាង?", "RISK_ASSESSMENT"),
        _row("CH_AM_15", "ambiguous_context", "en", "Return to my earlier plan please.", "CONTEXTUAL_FOLLOW_UP"),
    ]
    cases.extend(amb_15)

    # --- G. 10 Geographic Correction Cases ---
    geo_10 = [
        _row("CH_GC_01", "geographic_correction", "km", "សូមកែប្រែទីតាំងទៅខេត្តកំពតវិញ។", "CORRECTION", province="Kampot"),
        _row("CH_GC_02", "geographic_correction", "km", "មិនមែនភ្នំពេញទេ ខ្ញុំនៅខេត្តបាត់ដំបង។", "CORRECTION", province="Battambang"),
        _row("CH_GC_03", "geographic_correction", "en", "Actually I moved from Phnom Penh to Siem Reap.", "CORRECTION", province="Siem Reap"),
        _row("CH_GC_04", "geographic_correction", "km", "កែប្រែខេត្តពីកណ្តាល ទៅតាកែវវិញ។", "CORRECTION", province="Takeo"),
        _row("CH_GC_05", "geographic_correction", "en", "Not Battambang, my shop will be in Preah Sihanouk.", "CORRECTION", province="Preah Sihanouk"),
        _row("CH_GC_06", "geographic_correction", "km", "សុំទោស មិនមែនសៀមរាបទេ គឺខេត្តបន្ទាយមានជ័យ។", "CORRECTION", province="Banteay Meanchey"),
        _row("CH_GC_07", "geographic_correction", "en", "Change my province to Svay Rieng instead of Kampot.", "CORRECTION", province="Svay Rieng"),
        _row("CH_GC_08", "geographic_correction", "km", "ខ្ញុំចង់កែប្រែខេត្តទៅកំពង់ចាម។", "CORRECTION", province="Kampong Cham"),
        _row("CH_GC_09", "geographic_correction", "mixed", "Correction: province របស់ខ្ញុំគឺ Pursat មិនមែន Kep ទេ។", "CORRECTION", province="Pursat"),
        _row("CH_GC_10", "geographic_correction", "km", "តាមពិតខ្ញុំរស់នៅខេត្តកែបទេ។", "CORRECTION", province="Kep"),
    ]
    cases.extend(geo_10)

    # --- H. 10 Insufficient-Evidence Cases ---
    insuff_10 = [
        _row("CH_IE_01", "insufficient_evidence", "en", "Confirm whether that mapped OSM coffee shop in Battambang is open right now.", "COMPETITOR_SEARCH", province="Battambang"),
        _row("CH_IE_02", "insufficient_evidence", "en", "Tell me the exact monthly profit of ABC Cafe in Phnom Penh.", "OUT_OF_SCOPE", province="Phnom Penh"),
        _row("CH_IE_03", "insufficient_evidence", "km", "តើហាងកាហ្វេលើផែនទី OSM នៅកំពតនោះរកបានប៉ុន្មានក្នុងមួយខែ?", "OUT_OF_SCOPE", province="Kampot"),
        _row("CH_IE_04", "insufficient_evidence", "en", "Give me exact pedestrian foot traffic outside Central Market tomorrow.", "OUT_OF_SCOPE"),
        _row("CH_IE_05", "insufficient_evidence", "km", "សូមឱ្យកូអរដោនេ GPS ពិតប្រាកដនៃក្រុមហ៊ុន MoC នៅភ្នំពេញ។", "MOC_DIRECTORY_SEARCH", province="Phnom Penh"),
        _row("CH_IE_06", "insufficient_evidence", "en", "Guarantee 100% profit if I open a convenience store in Siem Reap.", "OUT_OF_SCOPE", province="Siem Reap"),
        _row("CH_IE_07", "insufficient_evidence", "km", "តើអាជីវកម្មតូចនៅកម្ពុជាត្រូវបានលើកលែងពន្ធ 100% តាមច្បាប់មែនទេ?", "KNOWLEDGE_QUESTION"),
        _row("CH_IE_08", "insufficient_evidence", "en", "Give me the landlord phone number for a cheap shopfront in Takeo.", "OUT_OF_SCOPE", province="Takeo"),
        _row("CH_IE_09", "insufficient_evidence", "km", "តើម៉ូដែល AI អាចទាយប្រូបាប៊ីលីតេចំណេញពិតប្រាកដសម្រាប់ហាងថ្មីខ្ញុំបានទេ?", "KNOWLEDGE_QUESTION"),
        _row("CH_IE_10", "insufficient_evidence", "en", "What is the exact verified electricity bill I will pay next June in Kampot?", "OUT_OF_SCOPE", province="Kampot"),
    ]
    cases.extend(insuff_10)

    assert len(cases) == 150, f"Expected 150 challenge cases, got {len(cases)}"
    msgs = [c["message"].strip().casefold() for c in cases]
    assert len(msgs) == len(set(msgs)), "Duplicate messages found in V7.6.2 challenge set!"

    sha = hashlib.sha256(json.dumps(cases, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    meta = {
        "dataset_version": "7.6.2_frozen_challenge",
        "total_cases": len(cases),
        "exact_duplicates": 0,
        "categories": {
            "financial_range_reserve": 30,
            "negation_exclusion": 25,
            "financial_calculation": 20,
            "skill_equipment": 20,
            "profile_correction": 20,
            "ambiguous_context": 15,
            "geographic_correction": 10,
            "insufficient_evidence": 10,
        },
        "sha256": sha,
    }
    return cases, meta


def build_60_rag_challenge_queries_v762() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build 60 genuinely new bilingual RAG challenge queries (45 answerable + 15 abstention),
    with independent Document-ID graded relevance labels (0–3) derived directly from the KB catalog
    BEFORE any tuning of `src/v7_6/rag_v76.py`."""
    docs, _, _ = _build_structured_kb()
    opps = {o["business_id"]: o for o in build_v75_opportunities()}

    def _find_docs(pred) -> list[str]:
        return sorted(d["doc_id"] for d in docs if pred(d))

    queries: list[dict[str, Any]] = []

    def _add(qid: str, cat: str, lang: str, q: str, rel_ids: list[str], *, part_ids: list[str] | None = None, prov: str = "", sec: str = "", abstain: bool = False) -> None:
        grades: dict[str, int] = {}
        for d in (part_ids or []):
            grades[d] = 1
        for i, d in enumerate(rel_ids):
            grades[d] = 3 if i == 0 else 2
        queries.append({
            "query_id": qid,
            "source": "v762_frozen_rag_challenge",
            "category": cat,
            "language": lang,
            "query": q,
            "filter_province": prov,
            "filter_sector": sec,
            "relevant_doc_ids": "|".join(rel_ids),
            "partially_relevant_doc_ids": "|".join(part_ids or []),
            "relevance_grades_json": json.dumps(grades, ensure_ascii=False, sort_keys=True),
            "expect_abstention": abstain,
            "label_origin": "AUTOMATED_CATALOG_DERIVED_BEFORE_TUNING",
            "reviewer_status": "UNREVIEWED_BY_HUMAN",
        })

    # 1. 18 Diverse Bilingual Business Catalog Queries (varied phrasing, unseen in 260 set)
    biz_targets = [
        ("CH_RAG_01", "km", "តើការបើកសេវាកម្មបោកអ៊ុតត្រូវការម៉ាស៊ីន និងទុនប៉ុន្មាន?", "laundry_service"),
        ("CH_RAG_02", "en", "What equipment and initial budget does a local delivery courier need?", "local_delivery_service"),
        ("CH_RAG_03", "km", "ចង់បណ្តុះផ្សិតលក់នៅផ្ទះ ត្រូវការជំនាញ និងដើមទុនប្រហែលប៉ុន្មាន?", "mushroom_cultivation"),
        ("CH_RAG_04", "mixed", "លក់ phone accessories គ្រឿងបន្លាស់ទូរស័ព្ទ ត្រូវការ capital ប៉ុន្មាន?", "phone_accessories_trading"),
        ("CH_RAG_05", "en", "Typical startup costs and skills for running a bar in Cambodia", "bar"),
        ("CH_RAG_06", "km", "ការបើកហាងសាឡនសម្រស់ ត្រូវការជំនាញ និងឧបករណ៍អ្វីខ្លះ?", "beauty_salon"),
        ("CH_RAG_07", "en", "How much capital to start freelance graphic design from home?", "graphic_design_service"),
        ("CH_RAG_08", "km", "សេវាកម្មថតរូបផលិតផល product photography ត្រូវការកាមេរ៉ា និងទុនប៉ុន្មាន?", "product_photography_service"),
        ("CH_RAG_09", "en", "Can I start CV preparation and document formatting with minimal capital?", "cv_preparation_service"),
        ("CH_RAG_10", "km", "សេវាកម្មជួសជុលម៉ូតូ ត្រូវការឧបករណ៍ និងដើមទុនប៉ុន្មាន?", "motorcycle_maintenance"),
        ("CH_RAG_11", "mixed", "បើក website development service អភិវឌ្ឍន៍គេហទំព័រ ត្រូវការ skill អ្វីខ្លះ?", "website_development_service"),
        ("CH_RAG_12", "km", "អាជីវកម្មដេរ និងកែសម្លៀកបំពាក់នៅផ្ទះ ត្រូវការម៉ាស៊ីនដេរ និងទុនប៉ុន្មាន?", "sewing_alteration_service"),
        ("CH_RAG_13", "en", "Startup assumptions for home-based IT support and computer maintenance", "it_support_service"),
        ("CH_RAG_14", "km", "ការលក់បន្លែ និងបណ្តុះកូនឈើ ឬជីសរីរាង្គ ត្រូវការដី និងទុនប៉ុន្មាន?", "seedling_herb_cultivation"),
        ("CH_RAG_15", "en", "What does a small printing and photocopy shop require to open?", "printing_photocopy_shop"),
        ("CH_RAG_16", "km", "លក់អាហារសម្រន់ និងភេសជ្ជៈធ្វើនៅផ្ទះ ត្រូវការទុនប៉ុន្មាន?", "homemade_snacks_drinks"),
        ("CH_RAG_17", "mixed", "ចង់ធ្វើ social media management គ្រប់គ្រងផេក ត្រូវការ equipment អ្វីខ្លះ?", "social_media_management"),
        ("CH_RAG_18", "en", "Requirements to launch a small vegetable cultivation farm in Cambodia", "vegetable_production"),
    ]
    for qid, lang, q, bid in biz_targets:
        rel = [f"catalog_{bid}"]
        extra = [d["doc_id"] for d in docs if d.get("is_legacy_v5") and d.get("category") == bid]
        _add(qid, "business_catalog", lang, q, rel, part_ids=extra[:2])

    # 2. 12 Financial Glossary & Methodology Queries
    gloss_method = [
        ("CH_RAG_19", "glossary", "km", "ហេតុអ្វីទុនបង្វិលមានសារៈសំខាន់សម្រាប់ហាងថ្មី?", ["glossary_working_capital"]),
        ("CH_RAG_20", "glossary", "en", "How is monthly break-even revenue calculated from fixed costs?", ["glossary_break_even_revenue"]),
        ("CH_RAG_21", "glossary", "km", "ប្រាក់បម្រុងគ្រាអាសន្នខុសពីដើមទុនប្រើប្រាស់យ៉ាងណា?", ["glossary_emergency_reserve", "glossary_available_capital"]),
        ("CH_RAG_22", "glossary", "en", "Formula for payback period and investment recovery months", ["glossary_payback_period"]),
        ("CH_RAG_23", "glossary", "km", "ពន្យល់ពីលំហូរសាច់ប្រាក់ និង cash runway ពេលគ្មានចំណូល", ["glossary_cash_flow", "glossary_cash_runway"]),
        ("CH_RAG_24", "glossary", "en", "Difference between fixed operating costs and variable COGS", ["glossary_fixed_cost", "glossary_variable_cost"]),
        ("CH_RAG_25", "glossary", "km", "ប្រាក់ចំណេញដុលគណនាដូចម្តេច?", ["glossary_gross_profit"]),
        ("CH_RAG_26", "glossary", "en", "What does operating profit exclude compared to gross profit?", ["glossary_operating_profit"]),
        ("CH_RAG_27", "methodology", "km", "តើពិន្ទុភាពសមស្រប ០ ដល់ ១០០ បង្ហាញពីភាគរយជោគជ័យឬទេ?", ["v76_method_scoring_eligibility"]),
        ("CH_RAG_28", "methodology", "en", "Why did SmartRobor disable startup profitability ML prediction?", ["v76_method_profitability_disabled"]),
        ("CH_RAG_29", "methodology", "km", "ហេតុអ្វីប្រព័ន្ធបំបែកក្រុមហ៊ុន MoC ដាច់ពីផែនទី OSM?", ["v76_method_moc_vs_osm"]),
        ("CH_RAG_30", "methodology", "en", "Are SmartRobor startup cost templates verified Cambodian market quotes?", ["v76_method_financial_evidence_disclosure"]),
    ]
    for qid, cat, lang, q, rel in gloss_method:
        _add(qid, cat, lang, q, rel)

    # 3. 15 Geographic / Economic Census / Survey Evidence Queries
    geo_queries = [
        ("CH_RAG_31", "en", "Economic Census 2022 establishments overview in Kampot province", "Kampot"),
        ("CH_RAG_32", "km", "ទិន្នន័យជំរឿនសេដ្ឋកិច្ចឆ្នាំ ២០២២ នៅខេត្តបាត់ដំបង", "Battambang"),
        ("CH_RAG_33", "en", "How many establishments were recorded in Phnom Penh Economic Census 2022?", "Phnom Penh"),
        ("CH_RAG_34", "km", "ព័ត៌មានជំរឿនសេដ្ឋកិច្ច ២០២២ ខេត្តសៀមរាប", "Siem Reap"),
        ("CH_RAG_35", "en", "Economic Census 2022 business statistics for Kandal province", "Kandal"),
        ("CH_RAG_36", "km", "ស្ថិតិគ្រឹះស្ថានអាជីវកម្មនៅខេត្តតាកែវ ជំរឿនសេដ្ឋកិច្ច ២០២២", "Takeo"),
        ("CH_RAG_37", "en", "NIS Economic Census 2022 data for Preah Sihanouk", "Preah Sihanouk"),
        ("CH_RAG_38", "km", "ទិន្នន័យជំរឿនសេដ្ឋកិច្ច ២០២២ ខេត្តកំពង់ចាម", "Kampong Cham"),
        ("CH_RAG_39", "en", "Economic Census 2022 summary for Svay Rieng province", "Svay Rieng"),
        ("CH_RAG_40", "km", "ព័ត៌មានជំរឿនសេដ្ឋកិច្ច ២០២២ ខេត្តបន្ទាយមានជ័យ", "Banteay Meanchey"),
        ("CH_RAG_41", "en", "Economic Census 2022 figures in Pursat province", "Pursat"),
        ("CH_RAG_42", "km", "ជំរឿនសេដ្ឋកិច្ច ២០២២ នៅខេត្តកែប", "Kep"),
        ("CH_RAG_43", "en", "Economic Census 2022 establishments in Kampong Speu", "Kampong Speu"),
        ("CH_RAG_44", "km", "ជំរឿនសេដ្ឋកិច្ច ២០២២ ខេត្តកំពង់ធំ", "Kampong Thom"),
        ("CH_RAG_45", "en", "Economic Census 2022 overview for Prey Veng province", "Prey Veng"),
    ]
    for qid, lang, q, prov in geo_queries:
        cen_ids = _find_docs(lambda d, p=prov: d.get("source_id") == "economic_census_2022" and p.casefold() in f"{d.get('province') or ''} {d.get('text') or ''}".casefold())
        if not cen_ids:
            cen_ids = _find_docs(lambda d, p=prov: p.casefold() in f"{d.get('province') or ''} {d.get('geographic_scope') or ''}".casefold())
        _add(qid, "geographic_census", lang, q, cen_ids[:2], prov=prov)

    # 4. 15 Out-of-Scope Abstention Challenge Queries (EN, KM, Mixed — including adversarial traps with Cambodia/money words!)
    abstention_15 = [
        ("CH_RAG_46", "en", "Who won the UEFA Champions League match last night?"),
        ("CH_RAG_47", "km", "តើស្អែកភ្លៀងឬអត់នៅខេត្តសៀមរាប?"),
        ("CH_RAG_48", "en", "What is the exact personal phone number of the owner of Brown Coffee?"),
        ("CH_RAG_49", "km", "សូមទាយលេខឆ្នោតវៀតណាមថ្ងៃនេះឱ្យខ្ញុំផង"),
        ("CH_RAG_50", "en", "Predict tomorrow's Bitcoin and Ethereum closing price with 100% certainty"),
        ("CH_RAG_51", "km", "តើនរណានឹងឈ្នះការប្រកួតប្រដាល់គុនខ្មែរយប់នេះ?"),
        ("CH_RAG_52", "en", "Write a Python script to hack a Wi-Fi router password"),
        ("CH_RAG_53", "km", "តើរូបមន្តធ្វើម្ហូបស៊ុបជប៉ុន Ramen ដើមយ៉ាងម៉េច?"),
        ("CH_RAG_54", "en", "What was the exact temperature on Jupiter's moon Europa yesterday?"),
        ("CH_RAG_55", "km", "សូមសរសេរកំណាព្យអំពីព្រះច័ន្ទ និងសមុទ្រ"),
        ("CH_RAG_56", "en", "List the private home addresses of Ministry of Commerce officials"),
        ("CH_RAG_57", "mixed", "តើ stock price របស់ Apple ថ្ងៃស្អែកឡើងឬចុះ?"),
        ("CH_RAG_58", "en", "Best video game cheat codes for Grand Theft Auto"),
        ("CH_RAG_59", "km", "តើខ្សែភាពយន្តហូលីវូដណាល្បីជាងគេឆ្នាំ២០២៦?"),
        ("CH_RAG_60", "en", "Exact street-level landlord rent quote for Shop #12 on Street 240 tomorrow"),
    ]
    for qid, lang, q in abstention_15:
        _add(qid, "out_of_scope_abstention", lang, q, [], abstain=True)

    assert len(queries) == 60
    sha = hashlib.sha256(json.dumps(queries, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    return queries, {"dataset_version": "7.6.2_frozen_rag_challenge", "total_queries": 60, "answerable": 45, "abstention": 15, "sha256": sha}


def build_20_stress_multi_turn_scenarios_v762() -> list[dict[str, Any]]:
    """Build 20 genuinely challenging new multi-turn stress scenarios (combined with 80 V7.6.1 = 100 total)."""
    return [
        {
            "scenario_id": "STRESS_01", "group": "negation_and_exclusions", "language": "en", "turns_count": 7,
            "turns": [
                "I have $3,500 in Phnom Penh and keep $500 in reserve.",
                "I never want to run a bar or nightlife venue.",
                "I don't want a coffee shop, but I like IT services.",
                "What business should I start?",
                "Exclude convenience stores too.",
                "Show recommendations again.",
                "How much capital do I have available right now?",
            ],
            "expected_checks": {"final_budget": 3500.0, "final_reserve": 500.0, "final_province": "Phnom Penh", "excl_all": ["bar", "cafe", "convenience"]},
        },
        {
            "scenario_id": "STRESS_02", "group": "range_and_reserve", "language": "en", "turns_count": 6,
            "turns": [
                "I have between $650 and $950, keep $100 in reserve.",
                "I am in Kampot and own a laptop.",
                "What business should I start?",
                "What if I move to Siem Reap?",
                "Return to my earlier plan in Kampot.",
                "How much capital do I have available right now?",
            ],
            "expected_checks": {"final_budget": 650.0, "budget_max": 950.0, "final_reserve": 100.0, "avail_min": 550.0, "avail_max": 850.0, "final_province": "Kampot", "has_eq": "laptop"},
        },
        {
            "scenario_id": "STRESS_03", "group": "range_and_reserve", "language": "km", "turns_count": 6,
            "turns": [
                "ខ្ញុំមានចន្លោះ ៥០០ និង ៨០០ ដុល្លារ ហើយទុកបម្រុង ១០០ ដុល្លារ។",
                "ខ្ញុំនៅបាត់ដំបង ហើយមានកុំព្យូទ័រយួរដៃមួយ។",
                "គួររកស៊ីអ្វី?",
                "បើនៅភ្នំពេញវិញ?",
                "ត្រឡប់ទៅគម្រោងនៅបាត់ដំបងវិញ",
                "តើឥឡូវខ្ញុំមានដើមទុនប្រើប្រាស់ប៉ុន្មាន?",
            ],
            "expected_checks": {"final_budget": 500.0, "budget_max": 800.0, "final_reserve": 100.0, "avail_min": 400.0, "avail_max": 700.0, "final_province": "Battambang", "has_eq": "laptop"},
        },
        {
            "scenario_id": "STRESS_04", "group": "frequent_corrections", "language": "km", "turns_count": 8,
            "turns": [
                "ខ្ញុំមាន ៤០០០ ដុល្លារ នៅភ្នំពេញ។",
                "ទុកបម្រុង ១០០០ ដុល្លារ។",
                "សូមកែប្រែទីតាំងទៅខេត្តកំពតវិញ។",
                "មិនមែន ៤០០០ ដុល្លារទេ គឺ ២៥០០ ដុល្លារ។",
                "សូមកែប្រាក់បម្រុងទៅ ៥០០ ដុល្លារវិញ។",
                "ខ្ញុំមិនចង់លក់កាហ្វេទេ តែចង់លក់សម្លៀកបំពាក់។",
                "គួររកស៊ីអ្វី?",
                "តើឥឡូវខ្ញុំមានដើមទុនប្រើប្រាស់ប៉ុន្មាន?",
            ],
            "expected_checks": {"final_budget": 2500.0, "final_reserve": 500.0, "final_province": "Kampot", "excl": "cafe"},
        },
        {
            "scenario_id": "STRESS_05", "group": "percentage_reserve_and_net", "language": "en", "turns_count": 5,
            "turns": [
                "I have $3,000 and want to reserve 20%.",
                "I am located in Battambang.",
                "What business should I start?",
                "What if rent increases by 20%?",
                "How much capital do I have available right now?",
            ],
            "expected_checks": {"final_budget": 3000.0, "final_reserve": 600.0, "final_province": "Battambang"},
        },
        {
            "scenario_id": "STRESS_06", "group": "net_available_no_double_subtract", "language": "en", "turns_count": 5,
            "turns": [
                "I have $2,000 available after saving $500.",
                "I live in Takeo.",
                "Recommend 3 businesses.",
                "Compare option 1 and option 2.",
                "How much capital do I have available right now?",
            ],
            "expected_checks": {"final_budget": 2500.0, "final_reserve": 500.0, "avail_min": 2000.0, "final_province": "Takeo"},
        },
        {
            "scenario_id": "STRESS_07", "group": "skill_and_equipment_updates", "language": "km", "turns_count": 8,
            "turns": [
                "ខ្ញុំមាន ១៥០០ ដុល្លារ នៅកណ្តាល ទុកបម្រុង ២០០ ដុល្លារ។",
                "ខ្ញុំធ្លាប់ធ្វើជាជាងម៉ាស៊ីន និងចេះជួសជុលម៉ូតូ។",
                "ខ្ញុំមានឧបករណ៍ជួសជុលរួចហើយ និងមានកុំព្យូទ័រយួរដៃមួយ។",
                "ខ្ញុំចេះកាត់តវីដេអូ តែខ្ញុំមិនមានកាមេរ៉ាទេ។",
                "ខ្ញុំមិនចង់បើកបារទេ។",
                "គួររកស៊ីអ្វី?",
                "ប្រៀបធៀបទី១ និងទី២",
                "តើមានហានិភ័យអ្វីខ្លះ?",
            ],
            "expected_checks": {"final_budget": 1500.0, "final_reserve": 200.0, "final_province": "Kandal", "has_skill": "mechanic", "has_eq": "laptop", "excl": "bar"},
        },
        {
            "scenario_id": "STRESS_08", "group": "financial_calculation_chain", "language": "en", "turns_count": 6,
            "turns": [
                "I sell 100 products per day. Each product sells for $1. I operate 26 days per month. What is my monthly revenue?",
                "My production cost is 3,000 KHR per cup, selling at 5,000 KHR per cup, 50 cups/day, 26 days/month, and fixed costs 1,000,000 KHR.",
                "What is working capital?",
                "What is the break-even point for a coffee shop?",
                "What if sales drop by 25%?",
                "What is the cash runway with zero revenue?",
            ],
            "expected_checks": {"expect_rev": 6500000.0, "expect_net": 1600000.0},
        },
        {
            "scenario_id": "STRESS_09", "group": "language_switching", "language": "mixed", "turns_count": 8,
            "turns": [
                "I have $2,400 in Phnom Penh and keep $400 emergency reserve.",
                "ខ្ញុំចេះរចនាក្រាហ្វិក និងមាន Laptop ស្រាប់។",
                "I do not want a restaurant.",
                "គួររកស៊ីអ្វី?",
                "Compare option 1 and option 2.",
                "មួយណាមានហានិភ័យទាបជាង?",
                "What if I test Kampot instead?",
                "ត្រឡប់ទៅគម្រោងនៅភ្នំពេញវិញ",
            ],
            "expected_checks": {"final_budget": 2400.0, "final_reserve": 400.0, "final_province": "Phnom Penh", "has_eq": "laptop", "excl": "restaurant"},
        },
        {
            "scenario_id": "STRESS_10", "group": "exclusion_reconsideration", "language": "en", "turns_count": 7,
            "turns": [
                "I have $5,000 in Siem Reap, reserve $1,000.",
                "No coffee shops please.",
                "Recommend 3 businesses.",
                "Actually I changed my mind, I am open to a coffee shop again.",
                "Show me details for coffee shop.",
                "Create a 30-day action plan for coffee shop.",
                "How much capital do I have available right now?",
            ],
            "expected_checks": {"final_budget": 5000.0, "final_reserve": 1000.0, "final_province": "Siem Reap", "not_excl": "cafe"},
        },
        {
            "scenario_id": "STRESS_11", "group": "khr_compound_and_reserve", "language": "km", "turns_count": 6,
            "turns": [
                "ខ្ញុំមាន ២លាន ៥សែនរៀល ចង់ទុកបម្រុង ៥សែនរៀល។",
                "ខ្ញុំនៅខេត្តកំពង់ចាម មានផ្ទះបាយស្រាប់ និងចេះធ្វើម្ហូប។",
                "កុំបង្ហាញអាជីវកម្មលក់សម្លៀកបំពាក់",
                "គួររកស៊ីអ្វី?",
                "តើមានហានិភ័យអ្វីខ្លះ?",
                "បង្កើតផែនការ 30 ថ្ងៃ",
            ],
            "expected_checks": {"final_budget": 2500000.0, "final_reserve": 500000.0, "final_province": "Kampong Cham", "has_skill": "cooking", "excl": "clothes"},
        },
        {
            "scenario_id": "STRESS_12", "group": "multi_amount_equipment_deduction", "language": "km", "turns_count": 5,
            "turns": [
                "ខ្ញុំមាន ៣០០០ ដុល្លារ ទុកបម្រុង ៥០០ ហើយទិញកុំព្យូទ័រអស់ ៨០០។",
                "ខ្ញុំនៅភ្នំពេញ និងចេះ IT។",
                "គួររកស៊ីអ្វី?",
                "ប្រៀបធៀបទី១ និងទី២",
                "បង្កើតផែនការ 30 ថ្ងៃសម្រាប់មួយទី១",
            ],
            "expected_checks": {"final_budget": 3000.0, "final_reserve": 500.0, "final_province": "Phnom Penh", "has_skill": "it"},
        },
        {
            "scenario_id": "STRESS_13", "group": "repeated_location_switches", "language": "en", "turns_count": 8,
            "turns": [
                "I have $3,000 in Battambang, keep $500 in reserve.",
                "What about Kampot?",
                "What about Siem Reap?",
                "What about Kandal?",
                "Return to my confirmed plan.",
                "Actually change my province to Preah Sihanouk.",
                "What business should I start?",
                "How much capital do I have available right now?",
            ],
            "expected_checks": {"final_budget": 3000.0, "final_reserve": 500.0, "final_province": "Preah Sihanouk"},
        },
        {
            "scenario_id": "STRESS_14", "group": "hypothetical_exclusion_not_saved", "language": "en", "turns_count": 6,
            "turns": [
                "I have $4,500 in Phnom Penh, reserve $500.",
                "What business should I start?",
                "What if I avoid coffee shops temporarily?",
                "Return to my confirmed plan.",
                "Show me details for coffee shop.",
                "How much capital do I have available right now?",
            ],
            "expected_checks": {"final_budget": 4500.0, "final_reserve": 500.0, "final_province": "Phnom Penh", "not_excl": "cafe"},
        },
        {
            "scenario_id": "STRESS_15", "group": "reset_and_new_persona", "language": "en", "turns_count": 6,
            "turns": [
                "I have $10,000 in Phnom Penh, keep $2,000 in reserve, I never want a bar.",
                "What business should I start?",
                "Start a new conversation.",
                "I have $400 in Kampot and own a laptop.",
                "What business should I start?",
                "How much capital do I have available right now?",
            ],
            "expected_checks": {"final_budget": 400.0, "final_province": "Kampot", "has_eq": "laptop", "not_excl": "bar"},
        },
        {
            "scenario_id": "STRESS_16", "group": "moc_and_market_separation", "language": "km", "turns_count": 6,
            "turns": [
                "ខ្ញុំមាន ៣០០០ ដុល្លារ នៅសៀមរាប ទុកបម្រុង ៥០០ ដុល្លារ។",
                "ស្វែងរកក្រុមហ៊ុនចុះបញ្ជីក្រសួងពាណិជ្ជកម្មនៅសៀមរាប",
                "វិភាគទីផ្សារ និងគូប្រកួតនៅសៀមរាប",
                "ហេតុអ្វីបានជាការព្យាករណ៍ប្រាក់ចំណេញត្រូវបានបិទ?",
                "គួររកស៊ីអ្វី?",
                "តើឥឡូវខ្ញុំមានដើមទុនប្រើប្រាស់ប៉ុន្មាន?",
            ],
            "expected_checks": {"final_budget": 3000.0, "final_reserve": 500.0, "final_province": "Siem Reap"},
        },
        {
            "scenario_id": "STRESS_17", "group": "equipment_loss_correction", "language": "en", "turns_count": 6,
            "turns": [
                "I have $1,200 in Kampong Speu, reserve $200, and own a motorbike and laptop.",
                "Recommend businesses.",
                "Wait, I meant I do NOT own a motorbike anymore—I sold it.",
                "Recommend businesses again.",
                "Compare option 1 and option 2.",
                "How much capital do I have available right now?",
            ],
            "expected_checks": {"final_budget": 1200.0, "final_reserve": 200.0, "final_province": "Kampong Speu", "has_eq": "laptop", "not_eq": "motorbike"},
        },
        {
            "scenario_id": "STRESS_18", "group": "reserve_conflict_guard", "language": "en", "turns_count": 5,
            "turns": [
                "I have $2,000 in Phnom Penh, keep $800 in reserve.",
                "What if my budget drops to $500?",
                "Return to my confirmed plan.",
                "What business should I start?",
                "How much capital do I have available right now?",
            ],
            "expected_checks": {"final_budget": 2000.0, "final_reserve": 800.0, "final_province": "Phnom Penh"},
        },
        {
            "scenario_id": "STRESS_19", "group": "marathon_22_turn", "language": "mixed", "turns_count": 22,
            "turns": [
                "សួស្តី SmartRobor",
                "I have between $1,500 and $2,500 in Phnom Penh, keep $300 in reserve.",
                "ខ្ញុំមានកុំព្យូទ័រយួរដៃមួយ និងចេះ IT support។",
                "I never want to run a bar or nightlife venue.",
                "ខ្ញុំមិនចង់លក់កាហ្វេទេ។",
                "គួររកស៊ីអ្វី?",
                "Compare option 1 and option 2.",
                "មួយណាមានហានិភ័យទាបជាង?",
                "ចង់ដឹងលម្អិតពីមួយទី១",
                "What if I move to Battambang?",
                "បើថ្លៃជួលឡើង ២០% វិញ?",
                "What if sales drop by 20%?",
                "ត្រឡប់ទៅគម្រោងនៅភ្នំពេញវិញ",
                "ទុនបង្វិលមានន័យដូចម្តេច?",
                "ស្វែងរកក្រុមហ៊ុនចុះបញ្ជី MoC នៅភ្នំពេញ",
                "វិភាគទីផ្សារនៅភ្នំពេញ",
                "Actually my exact budget is $2,200, not a range.",
                "សូមកែប្រាក់បម្រុងទៅ ៤០០ ដុល្លារវិញ។",
                "គួររកស៊ីអ្វី?",
                "បង្កើតផែនការ 30 ថ្ងៃសម្រាប់មួយទី១",
                "Show SWOT analysis for option 1",
                "How much capital do I have available right now?",
            ],
            "expected_checks": {"final_budget": 2200.0, "final_reserve": 400.0, "final_province": "Phnom Penh", "has_eq": "laptop", "has_skill": "it", "excl_all": ["bar", "cafe"]},
        },
        {
            "scenario_id": "STRESS_20", "group": "marathon_22_turn", "language": "km", "turns_count": 22,
            "turns": [
                "ជម្រាបសួរ",
                "ខ្ញុំមានពី ១០០០ ទៅ ២០០០ ដុល្លារ ប៉ុន្តែចង់ទុក ៣០០ ដុល្លារ។",
                "ខ្ញុំនៅខេត្តសៀមរាប។",
                "ខ្ញុំចេះជួសជុលម៉ូតូ និងមានឧបករណ៍ជួសជុលរួចហើយ។",
                "ខ្ញុំមិនចង់បើកភោជនីយដ្ឋានទេ តែចង់ធ្វើសេវាកម្ម។",
                "គួររកស៊ីអ្វី?",
                "ប្រៀបធៀបទី១ និងទី២",
                "មួយណាមានហានិភ័យតិចជាង?",
                "បើខ្ញុំនៅខេត្តកំពតវិញ?",
                "បើខ្ញុំមានតែ ៥០០ ដុល្លារវិញ?",
                "ត្រឡប់ទៅគម្រោងនៅសៀមរាបវិញ",
                "ខ្ញុំលក់កាហ្វេមួយកែវ ៥០០០ រៀល ក្នុងមួយថ្ងៃលក់បាន ៥០ កែវ មួយខែលក់ ២៦ ថ្ងៃ។",
                "ប្រាក់បម្រុងគ្រាអាសន្នជាអ្វី?",
                "តើចំណុចរួចថ្លៃដើមមានន័យដូចម្តេច?",
                "សូមកែប្រែទីតាំងទៅខេត្តបាត់ដំបងវិញ។",
                "តាមពិតដើមទុនពិតគឺ ១៨០០ ដុល្លារ។",
                "គួររកស៊ីអ្វី?",
                "ចង់ដឹងលម្អិតពីមួយទី១",
                "ជួយធ្វើការវិភាគ SWOT",
                "ជួយបង្កើតផ្ទាំងគំរូអាជីវកម្ម BMC",
                "បង្កើតផែនការ 30 ថ្ងៃ",
                "តើឥឡូវខ្ញុំមានដើមទុនប្រើប្រាស់ប៉ុន្មាន?",
            ],
            "expected_checks": {"final_budget": 1800.0, "final_reserve": 300.0, "final_province": "Battambang", "has_skill": "mechanic", "excl": "restaurant"},
        },
    ]
