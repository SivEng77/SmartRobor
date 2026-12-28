"""V7.1 17-Section Domain-Personalized Structured JSON Business Plan Generator.

Upgrades over V7.0:
- Deep domain personalization across 10 concrete Cambodian business archetypes
  (coffee shop, restaurant, online clothing store, computer repair, IT support,
   phone repair, laundry, agriculture, digital marketing, home-based business) —
  eliminating generic repeated paragraphs across distinct business categories.
- Explicit 4-part epistemic breakdown on plans: Known / Assumed / Needs Verification / Next Steps.
- Real event-driven progress callbacks (on_stage) and cancellation checks (cancel_event)
  for Phase 6 background jobs.
- Full section-level generation attribution (total, llm, deterministic, fallback, cached, failed_attempts).
"""

from __future__ import annotations

import threading
import time
from datetime import datetime, timezone
from typing import Callable

from src.v7 import ENGINE_NAME, VERSION
from src.v7.financial.engine import compute_financial_plan
from src.v7.market.intelligence import analyze_market_and_competitors
from src.v7.market.suppliers import build_supplier_plan
from src.v7.services.llm_rag import generate_grounded_narrative, retrieve_grounding_evidence
from src.v7.strategy.canvas import generate_canvas
from src.v7.strategy.marketing import generate_marketing_strategy
from src.v7.strategy.roadmap import generate_roadmap
from src.v7.strategy.swot import generate_swot
from src.v7.validation.schemas import SECTION_KEYS
from src.v7_1.jobs import PROGRESS_STAGES

SECTION_TITLES: dict[str, tuple[str, str]] = {
    "cover_page": ("1. Cover Page", "១. ទំព័រក្រប"),
    "executive_summary": ("2. Executive Summary", "២. សេចក្ដីសង្ខេបប្រតិបត្តិ"),
    "business_description": ("3. Business Description", "៣. ការពិពណ៌នាអាជីវកម្ម"),
    "problem_solution": ("4. Problem and Solution", "៤. បញ្ហា និងដំណោះស្រាយ"),
    "market_analysis": ("5. Market Analysis", "៥. ការវិភាគទីផ្សារ"),
    "customer_analysis": ("6. Customer Analysis", "៦. ការវិភាគអតិថិជន"),
    "competitor_analysis": ("7. Competitor Analysis", "៧. ការវិភាគគូប្រកួតប្រជែង"),
    "swot_analysis": ("8. SWOT Analysis", "៨. ការវិភាគ SWOT"),
    "business_model_canvas": ("9. Business Model Canvas", "៩. ផ្ទាំងគំរូអាជីវកម្ម (BMC)"),
    "marketing_strategy": ("10. Marketing Strategy", "១០. យុទ្ធសាស្ត្រទីផ្សារ"),
    "operational_plan": ("11. Operational Plan", "១១. ផែនការប្រតិបត្តិការ"),
    "organization_management": ("12. Organization and Management", "១២. ការរៀបចំ និងការគ្រប់គ្រង"),
    "financial_plan": ("13. Financial Plan", "១៣. ផែនការហិរញ្ញវត្ថុ"),
    "risk_management": ("14. Risk Management", "១៤. ការគ្រប់គ្រងហានិភ័យ"),
    "implementation_roadmap": ("15. Implementation Roadmap", "១៥. ផែនទីសកម្មភាពអនុវត្ត"),
    "conclusion": ("16. Conclusion", "១៦. សេចក្ដីសន្និដ្ឋាន"),
    "references_assumptions": ("17. References and Assumptions", "១៧. ឯកសារយោង និងការសន្មត"),
}

# Domain-specific personalization profiles for the 10 key Cambodian SME archetypes
DOMAIN_PROFILES: dict[str, dict] = {
    "cafe": {
        "label_en": "Specialty & Everyday Coffee Shop",
        "label_km": "ហាងកាហ្វេប្រចាំថ្ងៃ និងកាហ្វេពិសេស",
        "core_problem_en": "Commuters, students, and office workers seek consistent coffee flavor, fast morning service, reliable Wi-Fi, and fair cup pricing.",
        "core_problem_km": "និស្សិត និងបុគ្គលិកការិយាល័យត្រូវការកាហ្វេរសជាតិស្ថិតស្ថេរ សេវារហ័សពេលព្រឹក វ៉ាយហ្វាយល្អ និងតម្លៃសមរម្យ។",
        "ops_workflow": "Morning espresso calibration, milk/ice stock check, peak 7:00–10:30 beverage fulfillment, afternoon delivery batching, and end-of-day cup-yield reconciliation.",
        "qc_items": ["Standardized espresso extraction recipe & gram weights", "Daily ice, milk, and bean freshness log", "Beverage prep under 3 minutes during morning rush"],
        "validation_qs": [
            "How many iced coffees or teas do you buy per week and at what price point?",
            "Do you prefer quick grab-and-go morning pickup, delivery apps, or seating with Wi-Fi?",
            "What makes you switch away from your current neighborhood cafe?",
        ],
    },
    "restaurant": {
        "label_en": "Local Dining & Family Restaurant",
        "label_km": "ភោជនីយដ្ឋាន និងអាហារដ្ឋានគ្រួសារ",
        "core_problem_en": "Families and lunchtime diners want hygienic freshly cooked meals, predictable portion sizes, and fast table turnover.",
        "core_problem_km": "គ្រួសារ និងអ្នកធ្វើការត្រូវការម្ហូបស្រស់ស្អាត អនាម័យខ្ពស់ បរិមាណសមរម្យ និងសេវារហ័ស។",
        "ops_workflow": "Early wet-market produce sourcing, kitchen prep (mise en place), lunch/dinner rush cooking, food-waste tracking, and nightly ingredient cost audit.",
        "qc_items": ["Cold-chain & fresh-produce inspection before prep", "Portion-weight control to protect food-cost ratio", "Kitchen hygiene & food-safety daily checklist"],
        "validation_qs": [
            "How often do you dine out or order lunch sets each week, and what is your typical spend per person?",
            "Which local dishes or combo meals feel overpriced or inconsistent nearby?",
            "Would you pre-order group lunch boxes via Telegram?",
        ],
    },
    "clothes": {
        "label_en": "Online & Boutique Clothing Store",
        "label_km": "ហាងលក់សម្លៀកបំពាក់អនឡាញ និងរាយ",
        "core_problem_en": "Fashion buyers struggle with inaccurate sizing, slow delivery confirmation, and inconsistent fabric quality in social-commerce shops.",
        "core_problem_km": "អ្នកទិញសម្លៀកបំពាក់អនឡាញជួបបញ្ហាទំហំមិនត្រូវ សាច់ក្រណាត់ខុសរូបភាព និងការដឹកជញ្ជូនយឺត។",
        "ops_workflow": "Weekly style curation & size measurement photos, Facebook/TikTok live selling, Telegram order confirmation, courier dispatch, and size-exchange tracking.",
        "qc_items": ["Actual garment measurements published per SKU", "Pre-dispatch stitching and defect inspection", "Clear 48-hour size-exchange policy"],
        "validation_qs": [
            "What clothing styles and price brackets do you most frequently purchase via Facebook or TikTok?",
            "What hesitations stop you from buying clothes online from a new seller?",
            "Do you prefer KHQR prepayment or cash-on-delivery with local couriers?",
        ],
    },
    "computer_repair": {
        "label_en": "Computer & Laptop Repair Workshop",
        "label_km": "សេវាជួសជុលកុំព្យូទ័រ និងឡេបថប",
        "core_problem_en": "Students and small offices face unexpected laptop hardware/OS failures and worry about opaque repair pricing or data loss.",
        "core_problem_km": "និស្សិត និងការិយាល័យខ្នាតតូចជួបបញ្ហាកុំព្យូទ័រខូចភ្លាមៗ និងបារម្ភពីតម្លៃជួសជុលមិនច្បាស់លាស់ ឬបាត់បង់ទិន្នន័យ។",
        "ops_workflow": "Intake diagnostic checklist & customer data-backup consent, written quotation before parts replacement, bench repair/SSD/RAM upgrade, burn-in testing, and 30-day warranty handoff.",
        "qc_items": ["Written pre-repair diagnostic & parts price quote", "Data-privacy consent & backup verification", "Post-repair thermal & stress test before return"],
        "validation_qs": [
            "What laptop or desktop problems have forced you to seek repair in the last 12 months?",
            "Would you pay for same-day SSD/RAM upgrades or preventive cleaning near your campus/office?",
            "What repair warranty length gives you confidence to trust an independent technician?",
        ],
    },
    "office_it": {
        "label_en": "IT Support & Managed Tech Service",
        "label_km": "សេវាគាំទ្រព័ត៌មានវិទ្យា (IT Support)",
        "core_problem_en": "Cambodian SMEs, clinics, and shops need dependable Wi-Fi, POS setup, printer/PC troubleshooting, and cloud backups without hiring full-time IT staff.",
        "core_problem_km": "សហគ្រាសខ្នាតតូចត្រូវការការតម្លើងប្រព័ន្ធបណ្តាញ ម៉ាស៊ីន POS និងជួសជុលបច្ចេកទេសដោយមិនចាំបាច់ជួលបុគ្គលិក IT ពេញម៉ោង។",
        "ops_workflow": "Telegram ticket intake, remote triage or evening/scheduled on-site visit, network/POS maintenance log, and monthly retainer invoicing.",
        "qc_items": ["Standardized response-time SLA per service tier", "Documented client network & backup inventory", "Post-visit verification sign-off"],
        "validation_qs": [
            "How do you currently handle POS, Wi-Fi, or computer downtime in your shop or office?",
            "Would a fixed monthly on-call IT support retainer be more attractive than per-incident fees?",
            "Which evening or weekend maintenance windows minimize disruption to your staff?",
        ],
    },
    "phone_repair": {
        "label_en": "Mobile Phone Repair & Accessories",
        "label_km": "សេវាជួសជុលទូរស័ព្ទដៃ និងគ្រឿងបន្លាស់",
        "core_problem_en": "Smartphone users need fast screen/battery replacement with transparent OEM vs aftermarket part quality.",
        "core_problem_km": "អ្នកប្រើប្រាស់ទូរស័ព្ទត្រូវការប្តូរអេក្រង់ និងថ្មរហ័ស ដោយដឹងច្បាស់ពីគុណភាពគ្រឿងបន្លាស់ និងការធានា។",
        "ops_workflow": "Device intake & IMEI/condition log, part grade selection (original vs compatible), precision bench repair, touch/camera/charging check, and warranty receipt.",
        "qc_items": ["Pre- and post-repair 10-point hardware function test", "Clear labeling of part grade and warranty duration", "ESD-safe workstation handling"],
        "validation_qs": [
            "How much would you pay for a 60-minute screen or battery replacement with a 30-day warranty?",
            "Do you prefer visiting a physical counter or booking courier pickup/drop-off?",
            "Which phone brands and accessories do people around you most frequently need?",
        ],
    },
    "laundry": {
        "label_en": "Neighborhood Laundry & Ironing Service",
        "label_km": "សេវាបោកអ៊ុតសម្លៀកបំពាក់",
        "core_problem_en": "Busy workers, apartment tenants, and students lack time or balcony drying space during Cambodia's rainy season.",
        "core_problem_km": "អ្នករស់នៅបន្ទប់ជួល និស្សិត និងបុគ្គលិកខ្វះពេលវេលា និងកន្លែងហាលសម្លៀកបំពាក់ ជាពិសេសរដូវវស្សា។",
        "ops_workflow": "Per-kg weighing & garment tag logging, stain pre-treatment, wash/dry cycles, folding/pressing, and Telegram pickup/delivery notification.",
        "qc_items": ["Color-separation & delicate-fabric tagging to prevent damage", "Consistent detergent measurement & drum sanitization", "Same-day/24-hour turnaround tracking"],
        "validation_qs": [
            "How many kilograms of laundry do you wash weekly and what per-kg price feels fair?",
            "Would Telegram pickup and delivery from your residence increase how often you use laundry services?",
            "Do you need special care for work uniforms, bedding, or sneakers?",
        ],
    },
    "agriculture": {
        "label_en": "Agribusiness & Local Farm Produce",
        "label_km": "អាជីវកម្មកសិកម្ម និងផលិតផលកសិផលក្នុងស្រុក",
        "core_problem_en": "Buyers and provincial markets struggle with inconsistent seasonal produce grading, post-harvest spoilage, and unreliable farm-gate delivery.",
        "core_problem_km": "ទីផ្សារ និងអ្នកទិញជួបបញ្ហាគុណភាពកសិផលមិនស្មើគ្នា ការខូចខាតក្រោយប្រមូលផល និងការដឹកជញ្ជូនមិនទៀងទាត់។",
        "ops_workflow": "Crop/input scheduling aligned with wet/dry seasons, soil/water monitoring, harvest grading, packaging, and provincial wholesale or direct buyer dispatch.",
        "qc_items": ["Input-usage & safe-harvest interval record", "Weight and grade sorting before packing", "Post-harvest cooling/storage loss log"],
        "validation_qs": [
            "Which wholesale collectors, markets, or urban buyers will commit to recurring orders?",
            "What moisture, packaging, or grading standards determine top farm-gate prices?",
            "How do wet- vs dry-season yields impact cash flow during non-harvest months?",
        ],
    },
    "digital_marketing": {
        "label_en": "Digital Marketing & Content Studio",
        "label_km": "សេវាទីផ្សារឌីជីថល និងផលិតមាតិកា",
        "core_problem_en": "Local SMEs spend on boosted Facebook/TikTok posts without structured content calendars, clear KHQR lead funnels, or cost-per-inquiry tracking.",
        "core_problem_km": "អាជីវកម្មខ្នាតតូចចំណាយលើការផ្សព្វផ្សាយ Facebook/TikTok ដោយគ្មានផែនការមាតិកាច្បាស់លាស់ និងការវាស់វែងលទ្ធផល។",
        "ops_workflow": "Client discovery audit, monthly bilingual content calendar, short-form TikTok/Reels production, ad-spend reporting, and monthly KPI review.",
        "qc_items": ["Bilingual Khmer/English copy proofreading before publishing", "Transparent separation of agency fee vs client ad spend", "Monthly deliverables & inquiry tracking report"],
        "validation_qs": [
            "How much do local businesses currently spend monthly on content creation and social ads?",
            "Which deliverable—short videos, page management, or ad setup—solves their biggest bottleneck?",
            "What sample portfolio results would convince a business owner to sign a 3-month pilot?",
        ],
    },
    "car_repair": {
        "label_en": "Automotive Maintenance & Car Repair Garage",
        "label_km": "យានដ្ឋានជួសជុល និងថែទាំរថយន្ត",
        "core_problem_en": "Vehicle owners in Cambodia face unpredictable spare-part pricing, unclear diagnostic explanations, and long turnaround delays at informal workshops.",
        "core_problem_km": "ម្ចាស់រថយន្តជួបបញ្ហាតម្លៃគ្រឿងបន្លាស់មិនច្បាស់លាស់ ការពិនិត្យបញ្ហាមិនត្រឹមត្រូវ និងរយៈពេលជួសជុលយូរ។",
        "ops_workflow": "Vehicle intake & OBD-II diagnostic scan, itemized parts-and-labor written quote, bay repair & fluid/brake service, road-test safety check, and service-history handoff.",
        "qc_items": ["OBD-II pre- and post-repair fault code printout", "Itemized OEM vs aftermarket spare-part consent", "Torque, brake, and fluid safety inspection before delivery"],
        "validation_qs": [
            "What routine maintenance (oil, brakes, AC, battery) do nearby drivers perform most frequently?",
            "Would transparent upfront parts-and-labor pricing convince drivers to switch garages?",
            "Which vehicle brands (Toyota, Lexus, Ford, Honda) dominate traffic near your proposed bay?",
        ],
    },
    "home_based": {
        "label_en": "Lean Home-Based Venture",
        "label_km": "អាជីវកម្មខ្នាតតូចធ្វើនៅផ្ទះ",
        "core_problem_en": "Cost-sensitive local buyers want convenient made-to-order goods or services delivered via Telegram/courier without retail storefront markups.",
        "core_problem_km": "អតិថិជនត្រូវការផលិតផល ឬសេវាកម្មតាមការបញ្ជាទិញដែលមានតម្លៃសមរម្យ និងដឹកជញ្ជូនងាយស្រួល។",
        "ops_workflow": "Pre-order batching via Telegram/Facebook, home workspace prep with zero shop rent, scheduled local courier handoff, and strict household vs business cash separation.",
        "qc_items": ["Strict separation of household bills and business ledger", "Consistent packaging for courier transit", "Pre-order cutoff times matched to owner schedule"],
        "validation_qs": [
            "Will customers pre-order 24 hours ahead via Telegram or expect instant delivery?",
            "What delivery fee threshold causes buyers to abandon orders?",
            "Which neighborhood or workplace groups can host your first 20 trial orders?",
        ],
    },
}


def resolve_domain_profile(project_data: dict) -> dict:
    """Resolve the closest domain-specific archetype from category, name, business_type, and premises."""
    cat = (project_data.get("business_category") or "").casefold()
    bname = (project_data.get("business_name") or "").casefold()
    desc = (project_data.get("business_description") or "").casefold()
    prem = (project_data.get("available_premises") or "").casefold()
    joined = f"{cat} {bname} {desc}"

    if cat == "cafe" or any(w in joined for w in ("coffee", "cafe", "កាហ្វេ", "latte")):
        return DOMAIN_PROFILES["cafe"]
    if cat in ("restaurant", "fast_food") or any(w in joined for w in ("restaurant", "kitchen", "ភោជនីយដ្ឋាន", "អាហារ")):
        return DOMAIN_PROFILES["restaurant"]
    if cat == "clothes" or any(w in joined for w in ("cloth", "fashion", "boutique", "សម្លៀកបំពាក់", "ខោអាវ")):
        return DOMAIN_PROFILES["clothes"]
    if any(w in joined for w in ("computer repair", "laptop repair", "pc repair", "ជួសជុលកុំព្យូទ័រ")) or cat == "computer":
        return DOMAIN_PROFILES["computer_repair"]
    if cat in ("office_it", "620") or any(w in joined for w in ("it support", "tech support", "software", "ព័ត៌មានវិទ្យា")):
        return DOMAIN_PROFILES["office_it"]
    if cat == "mobile_phone" or any(w in joined for w in ("phone repair", "smartphone", "ទូរស័ព្ទ")):
        return DOMAIN_PROFILES["phone_repair"]
    if cat == "laundry" or any(w in joined for w in ("laundry", "បោកអ៊ុត", "wash")):
        return DOMAIN_PROFILES["laundry"]
    if cat in ("011", "012", "013", "014", "016", "agriculture") or any(w in joined for w in ("farm", "agri", "pepper", "កសិកម្ម")):
        return DOMAIN_PROFILES["agriculture"]
    if cat == "office_advertising_agency" or any(w in joined for w in ("digital marketing", "social media", "agency", "ទីផ្សារឌីជីថល")):
        return DOMAIN_PROFILES["digital_marketing"]
    if cat == "car_repair" or any(w in joined for w in ("car repair", "garage", "auto repair", "mechanic", "ជួសជុលរថយន្ត", "យានដ្ឋាន")):
        return DOMAIN_PROFILES["car_repair"]
    if prem == "home" or any(w in joined for w in ("home-based", "home based", "នៅផ្ទះ")):
        return DOMAIN_PROFILES["home_based"]
    # Fallback tailored dynamically to user's stated category
    return {
        "label_en": f"{project_data.get('business_category', 'Custom Venture').replace('_', ' ').title()} Venture",
        "label_km": f"អាជីវកម្ម {project_data.get('business_category', 'ផ្ទាល់ខ្លួន')}",
        "core_problem_en": f"Local customers in {project_data.get('province', 'Cambodia')} seek dependable {project_data.get('business_category', 'service')} quality and transparent pricing (hypothesis requiring interviews).",
        "core_problem_km": f"អតិថិជននៅ{project_data.get('province', 'កម្ពុជា')}ត្រូវការសេវាកម្ម/ផលិតផលដែលមានគុណភាពស្ថិតស្ថេរ និងតម្លៃច្បាស់លាស់ (សម្មតិកម្មត្រូវផ្ទៀងផ្ទាត់)។",
        "ops_workflow": f"{project_data.get('business_type', 'PHYSICAL')} fulfillment cycle covering customer intake, quality check, delivery/service completion, and daily cash reconciliation.",
        "qc_items": ["Written service/product standard checklist", "Daily expense & receipt reconciliation", "Customer feedback log after every sale"],
        "validation_qs": [
            f"How do target customers in {project_data.get('province', 'Cambodia')} currently meet this need?",
            "What price range and turnaround time make switching worthwhile?",
            "What recurring purchase frequency can be verified through 20 trial interviews?",
        ],
    }


def _collect_allowed_numbers(financial: dict, market: dict, project_data: dict) -> set[str]:
    nums: set[str] = set()

    def _walk(obj):
        if isinstance(obj, bool):
            return
        if isinstance(obj, (int, float)):
            nums.add(str(int(obj)) if float(obj).is_integer() else f"{obj:.2f}")
            nums.add(str(int(round(obj))))
        elif isinstance(obj, dict):
            for v in obj.values():
                _walk(v)
        elif isinstance(obj, list):
            for v in obj:
                _walk(v)

    _walk(financial)
    _walk(market.get("economic_census_2022"))
    _walk(market.get("moc_registered_layer", {}).get("province_total_registered_records"))
    _walk(market.get("osm_mapped_layer", {}).get("province_total_mapped_features"))
    _walk(project_data.get("investment_budget"))
    _walk(project_data.get("emergency_reserve"))
    return nums


def _build_epistemic_summary(project: dict, financial: dict, market: dict) -> dict:
    """Explicitly separate Known / Assumed / Needs Verification / Next Steps (Phase 8)."""
    d = project["data"]
    fin_ok = financial.get("status") == "COMPUTED"
    known = [
        f"Jurisdiction: {d['province']} (Economic Census 2022 records {market['economic_census_2022']['total_establishments']:,} establishments).",
        f"MoC partial snapshot: {market['moc_registered_layer']['province_total_registered_records']:,} registered entities (no GPS).",
        f"OpenStreetMap layer: {market['osm_mapped_layer']['province_total_mapped_features']:,} mapped features ({market['osm_mapped_layer']['same_category_mapped_in_province']} same-category).",
    ]
    if d.get("investment_budget") is not None:
        known.append(f"User-stated budget: {d.get('currency', 'USD')} {float(d['investment_budget']):,.2f} (reserve: {float(d.get('emergency_reserve') or 0):,.2f}).")

    assumed = []
    if fin_ok:
        assumed.append(f"Financial costs and daily sales are labeled {financial['evidence_status']} (NOT independently verified market averages).")
    else:
        assumed.append("Financial startup costs and sales volumes have not yet been supplied.")
    assumed.append("Target customer segments and purchase frequency remain planning hypotheses until interviewed.")

    needs_ver = [
        "Actual local customer demand and willingness to pay at proposed selling prices.",
        "Written quotations from at least 3 Cambodian equipment/inventory suppliers.",
        "Current GDT tax, MoC registration, and sector-specific licensing obligations.",
    ]
    if not market["radius_analysis"]["coordinates_provided"]:
        needs_ver.append("Physical micro-location foot traffic and unmapped street-level competitors (no GPS supplied).")

    next_steps = [
        "Conduct 20–30 structured customer validation interviews using Section 6 questions.",
        "Replace any simulated or estimated cost lines with written supplier quotes in Supplier Planning.",
        "Run a low-cost trial launch before signing multi-year leases or hiring full-time staff.",
    ]
    return {
        "what_is_known": known,
        "what_is_assumed": assumed,
        "what_requires_verification": needs_ver,
        "what_entrepreneur_should_do_next": next_steps,
    }


def _build_section_payload(
    key: str,
    project: dict,
    financial: dict,
    market: dict,
    suppliers: dict,
    canvas: dict,
    swot: dict,
    marketing: dict,
    roadmap: dict,
    rag_hits: list[dict],
    lang: str,
    use_llm: bool,
    extra_instruction: str = "",
) -> dict:
    km = lang == "km"
    d = project["data"]
    bname = d["business_name"]
    cat = d["business_category"]
    prov = d["province"]
    cur = d.get("currency", "USD")
    dom = resolve_domain_profile(d)
    epistemic = _build_epistemic_summary(project, financial, market)
    title_en, title_km = SECTION_TITLES[key]
    title = title_km if km else title_en
    fin_ok = financial.get("status") == "COMPUTED"
    allowed_nums = _collect_allowed_numbers(financial, market, d)
    is_prelim = project["completeness"]["completeness_pct"] < 80 or not fin_ok

    def t(en: str, kh: str) -> str:
        return kh if km else en

    structured: dict = {}
    narrative = ""
    # Only invoke LLM where language/reasoning adds value; keep numerical sections deterministic!
    llm_eligible = key in {
        "executive_summary",
        "business_description",
        "problem_solution",
        "marketing_strategy",
        "conclusion",
    }

    if key == "cover_page":
        structured = {
            "business_name": bname,
            "business_category": cat,
            "domain_archetype": dom["label_km"] if km else dom["label_en"],
            "project_title": d["project_name"],
            "location": f"{d['district'] + ', ' if d.get('district') else ''}{prov}, Cambodia",
            "generation_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "document_version": f"V{project['version']} (SmartRobor AI 7.1)",
            "branding": "SmartRobor AI — Intelligent Business Planning System",
            "plan_type": "PRELIMINARY_PLAN" if is_prelim else "FULL_STRUCTURED_PLAN",
        }
        narrative = t(
            f"Structured Business Plan for {bname} — {dom['label_en']} in {prov}, Cambodia. Prepared with SmartRobor AI V7.1.",
            f"ផែនការអាជីវកម្មសម្រាប់ {bname} — {dom['label_km']} នៅ{market['province_kh']} ប្រទេសកម្ពុជា។ រៀបចំដោយ SmartRobor AI V7.1។",
        )

    elif key == "executive_summary":
        cap = financial.get("capital_summary", {}) if fin_ok else {}
        bm = financial.get("base_metrics", {}) if fin_ok else {}
        fin_line = (
            t(
                f"Total startup capital budget is {cur} {cap['investment_budget']:,.2f} with {cur} {cap['emergency_reserve_protected']:,.2f} protected emergency reserve, leaving {cur} {cap['available_investment_capital']:,.2f} available against {cur} {cap['total_required_capital']:,.2f} required capital (funding gap: {cur} {cap['funding_gap']:,.2f}).",
                f"ដើមទុនចាប់ផ្តើមសរុបមាន {cur} {cap['investment_budget']:,.2f} ដោយទុកប្រាក់បម្រុងសម្រាប់គ្រាអាសន្ន {cur} {cap['emergency_reserve_protected']:,.2f} នៅសល់ទុនប្រើប្រាស់បាន {cur} {cap['available_investment_capital']:,.2f} ធៀបនឹងទុនត្រូវការសរុប {cur} {cap['total_required_capital']:,.2f} (កង្វះដើមទុន៖ {cur} {cap['funding_gap']:,.2f})។",
            )
            if fin_ok
            else t(
                "Financial assumptions are currently incomplete; enter startup costs, monthly expenses, and product pricing to compute deterministic break-even and cash flow figures.",
                "ព័ត៌មានហិរញ្ញវត្ថុមិនទាន់ពេញលេញទេ សូមបញ្ចូលដើមទុនចាប់ផ្តើម ចំណាយប្រតិបត្តិការ និងតម្លៃផលិតផល ដើម្បីគណនាចំណុចរួចថ្លៃដើម និងលំហូរសាច់ប្រាក់។",
            )
        )
        narrative = (
            t(
                f"{bname} is a planned {d['business_type'].lower()} {dom['label_en'].lower()} located in {prov} ({d.get('available_premises') or 'unspecified'} premises, team size {d.get('team_size', 1)}). ",
                f"{bname} គឺជាគម្រោង{dom['label_km']} បែប {d['business_type']} នៅ{market['province_kh']} (ទីតាំង៖ {d.get('available_premises') or 'មិនទាន់កំណត់'} · ក្រុមការងារ {d.get('team_size', 1)} នាក់)។ ",
            )
            + fin_line
            + " "
            + t(
                "All financial scenarios reflect user-provided or simulated assumptions and are NOT verified profitability predictions.",
                "សេណារីយ៉ូហិរញ្ញវត្ថុទាំងអស់ផ្អែកលើការសន្មតប៉ុណ្ណោះ មិនមែនជាការព្យាករណ៍ ឬការធានាប្រាក់ចំណេញទេ។",
            )
        )
        structured = {
            "business_concept": d.get("business_description") or f"{bname} — {dom['label_en']}",
            "objectives": d.get("business_objectives") or [t("Validate customer demand and reach monthly break-even sustainably", "ផ្ទៀងផ្ទាត់តម្រូវការអតិថិជន និងសម្រេចចំណុចរួចថ្លៃដើម")],
            "target_customers": d.get("target_customers") or [t("To be validated via customer interviews", "ត្រូវផ្ទៀងផ្ទាត់តាមរយៈការសម្ភាសន៍អតិថិជន")],
            "financial_summary": cap if fin_ok else {"status": "INCOMPLETE"},
            "break_even_revenue": bm.get("break_even_revenue"),
            "market_context_census_2022": market["economic_census_2022"]["total_establishments"],
            "main_opportunities": [x["description"] for x in swot["opportunities"][:2]],
            "main_risks": [x["description"] for x in swot["threats"][:2]],
            "epistemic_summary": epistemic,
        }

    elif key == "business_description":
        desc = d.get("business_description") or t(
            f"{bname} operates as a {dom['label_en'].lower()} in {prov}, focusing on practical execution under a {d['business_type'].lower()} operating model.",
            f"{bname} ដំណើរការជា{dom['label_km']} នៅ{market['province_kh']} ដោយផ្តោតលើគុណភាពសេវាកម្ម និងការគ្រប់គ្រងចំណាយប្រតិបត្តិការយ៉ាងម៉ត់ចត់។",
        )
        usp = d.get("unique_selling_proposition") or t("To be refined through direct customer validation interviews", "ត្រូវកែលម្អតាមមតិអតិថិជនគោលដៅ")
        structured = {
            "domain_archetype": dom["label_en"],
            "background": desc,
            "mission": t(f"Deliver dependable {dom['label_en'].lower()} offerings with disciplined cash-flow control in {prov}.", f"ផ្ដល់ផលិតផល និងសេវាកម្ម{dom['label_km']}ប្រកបដោយគុណភាព និងវិន័យហិរញ្ញវត្ថុនៅ{market['province_kh']}។"),
            "vision": t(f"Build a customer-validated, financially resilient {dom['label_en'].lower()} in Cambodia.", f"កសាង{dom['label_km']}ដែលរឹងមាំ និងមានអតិថិជនគាំទ្រពិតប្រាកដនៅកម្ពុជា។"),
            "products_and_services": d.get("products_services_summary") or [p["name"] for p in financial.get("products", [])] or [t("Define specific offerings in Step 6", "កំណត់ផលិតផល/សេវាកម្មក្នុងជំហានទី ៦")],
            "objectives": d.get("business_objectives") or [t("Complete 90-day validation and trial launch", "បញ្ចប់ការផ្ទៀងផ្ទាត់ និងការសាកល្បងបើកដំណើរការ ៩០ ថ្ងៃ")],
            "unique_value_proposition": usp,
            "operating_model": f"{d['business_type']} · Premises: {d.get('available_premises') or 'Unspecified'} · Hours/wk: {d.get('working_hours_per_week') or 'Unspecified'} · Team: {d.get('team_size', 1)}",
        }
        narrative = desc + " " + t(f"Unique value proposition: {usp}.", f"គុណតម្លៃស្នូល៖ {usp}។")

    elif key == "problem_solution":
        problems = d.get("customer_problems") or [t(dom["core_problem_en"] + " (Hypothesis — validate via interviews.)", dom["core_problem_km"] + " (សម្មតិកម្ម — ត្រូវផ្ទៀងផ្ទាត់ដោយសម្ភាសន៍)។")]
        usp = d.get("unique_selling_proposition") or t(f"Reliable {dom['label_en'].lower()} execution with transparent pricing", f"ការអនុវត្ត{dom['label_km']}ប្រកបដោយគុណភាព និងតម្លៃច្បាស់លាស់")
        structured = {
            "customer_problems": problems,
            "proposed_solutions": [t(f"{bname} addresses these needs through a lean {d['business_type'].lower()} {dom['label_en'].lower()} model.", f"{bname} ដោះស្រាយបញ្ហាទាំងនេះតាមរយៈគំរូ{dom['label_km']}បែប {d['business_type']}។")],
            "customer_benefits": [t("Predictable quality, clear pricing, and convenient KHQR/cash payment", "គុណភាពស្ថិតស្ថេរ តម្លៃច្បាស់លាស់ និងការទូទាត់ងាយស្រួលតាម KHQR")],
            "differentiation": usp,
            "verification_status": "HYPOTHESIS_REQUIRES_INTERVIEWS",
        }
        narrative = t(
            f"{dom['core_problem_en']} {bname} proposes a targeted solution centered on {usp}, subject to direct buyer validation in {prov}.",
            f"{dom['core_problem_km']} {bname} ស្នើដំណោះស្រាយដោយផ្ដោតលើ {usp} ដែលត្រូវផ្ទៀងផ្ទាត់ជាមួយអតិថិជនគោលដៅនៅ{market['province_kh']}។",
        )

    elif key == "market_analysis":
        structured = market | {
            "market_research_checklist": [
                f"Verify peak foot-traffic or online inquiry hours for {dom['label_en']} in {prov}",
                "Benchmark selling prices across at least 5 active local competitors",
                "Confirm seasonal demand dips (Khmer New Year, Pchum Ben, rainy season) with local buyers",
            ]
        }
        narrative = t(
            f"In {prov}, Economic Census 2022 recorded {market['economic_census_2022']['total_establishments']:,} establishments. "
            f"Separately, the partial MoC snapshot contains {market['moc_registered_layer']['province_total_registered_records']:,} registered companies (no GPS), "
            f"and OpenStreetMap records {market['osm_mapped_layer']['province_total_mapped_features']:,} mapped features. "
            "These counts provide administrative/map context only and NEVER measure local demand or market size.",
            f"នៅ{market['province_kh']} ជំរឿនសេដ្ឋកិច្ចឆ្នាំ២០២២ កត់ត្រាបានមូលដ្ឋានអាជីវកម្មចំនួន {market['economic_census_2022']['total_establishments']:,}។ "
            f"ដោយឡែក បញ្ជី MoC មានក្រុមហ៊ុនចុះបញ្ជីចំនួន {market['moc_registered_layer']['province_total_registered_records']:,} (គ្មាន GPS) "
            f"និងផែនទី OSM មានអាជីវកម្មចំនួន {market['osm_mapped_layer']['province_total_mapped_features']:,}។ "
            "តួលេខទាំងនេះជាការស្រាវជ្រាវទីផ្សារបឋមប៉ុណ្ណោះ មិនមែនជាទំហំទីផ្សារ ឬតម្រូវការអតិថិជនពិតទេ។",
        )

    elif key == "customer_analysis":
        segs = d.get("target_customers") or [t(f"Primary {dom['label_en'].lower()} buyers in {prov} (hypothesis)", f"អតិថិជនគោលដៅសម្រាប់{dom['label_km']}នៅ{market['province_kh']} (សម្មតិកម្ម)")]
        prefs = d.get("customer_preferences") or [t("Transparent pricing, reliable turnaround, and KHQR/cash convenience (hypothesis)", "តម្លៃសមរម្យ គុណភាពល្អ និងការទូទាត់ KHQR/សាច់ប្រាក់ (សម្មតិកម្ម)")]
        structured = {
            "target_segments": segs,
            "customer_needs": d.get("customer_problems") or [dom["core_problem_km"] if km else dom["core_problem_en"]],
            "behavior_hypotheses": prefs,
            "purchasing_considerations": ["Price-to-value perception", "Convenience & turnaround speed", "Word-of-mouth trust", "Repeat consistency"],
            "validation_questions": dom["validation_qs"],
        }
        narrative = t(
            f"Target customer segments ({', '.join(segs[:3])}) for {dom['label_en']} are planning hypotheses requiring 20–30 structured interviews before capital commitment.",
            f"ក្រុមអតិថិជនគោលដៅ ({', '.join(segs[:3])}) សម្រាប់{dom['label_km']} គឺជាសម្មតិកម្មដែលត្រូវសម្ភាសន៍ផ្ទាល់ចំនួន ២០–៣០ នាក់មុនវិនិយោគ។",
        )

    elif key == "competitor_analysis":
        structured = {
            "osm_same_category_in_province": market["osm_mapped_layer"]["same_category_mapped_in_province"],
            "nearby_mapped_competitors": market["osm_mapped_layer"]["nearby_mapped_competitors"],
            "radius_analysis": market["radius_analysis"],
            "moc_registered_sample": market["moc_registered_layer"]["sample_records"],
            "user_competitor_notes": d.get("competitor_notes") or None,
            "differentiation_opportunities": [d.get("unique_selling_proposition") or f"Consistent {dom['label_en'].lower()} quality, transparent pricing, and responsive service"],
            "limitations": market["strict_limitations"],
        }
        narrative = t(
            f"OpenStreetMap records {market['osm_mapped_layer']['same_category_mapped_in_province']} mapped feature(s) tagged '{cat}' in {prov}. "
            f"{'Radius analysis ran around supplied GPS coordinates.' if market['radius_analysis']['coordinates_provided'] else 'No GPS coordinates were supplied, so street-radius counts are omitted.'} "
            "MoC registrations are listed separately because they lack GPS and operating verification.",
            f"ផែនទី OSM កត់ត្រាបានគូប្រកួតប្រជែងប្រភេទ '{cat}' ចំនួន {market['osm_mapped_layer']['same_category_mapped_in_province']} នៅ{market['province_kh']}។ "
            "បញ្ជីចុះបញ្ជី MoC ត្រូវបានបង្ហាញដាច់ដោយឡែក ព្រោះគ្មានកូអរដោនេ GPS និងមិនទាន់ផ្ទៀងផ្ទាត់ស្ថានភាពដំណើរការ។",
        )

    elif key == "swot_analysis":
        structured = swot
        narrative = t(
            f"Personalized SWOT for {bname} ({dom['label_en']}) identifies {len(swot['strengths'])} strength(s), {len(swot['weaknesses'])} weakness(es), "
            f"{len(swot['opportunities'])} opportunity item(s), and {len(swot['threats'])} threat(s), separating observed evidence from hypotheses.",
            f"ការវិភាគ SWOT ផ្ទាល់ខ្លួនសម្រាប់ {bname} បង្ហាញពីចំណុចខ្លាំង {len(swot['strengths'])} ចំណុចខ្សោយ {len(swot['weaknesses'])} ឱកាស {len(swot['opportunities'])} និងឧបសគ្គ {len(swot['threats'])} ដោយញែកដាច់ភស្តុតាងពិត និងសម្មតិកម្ម។",
        )

    elif key == "business_model_canvas":
        structured = canvas
        narrative = t(
            f"Nine-block Business Model Canvas aligns {dom['label_en'].lower()} customer segments, value propositions, channels, resources, costs, and revenue streams. Items marked for confirmation require local verification.",
            f"ផ្ទាំងគំរូអាជីវកម្ម ៩ ផ្នែកសម្រាប់{dom['label_km']}តភ្ជាប់អតិថិជនគោលដៅ គុណតម្លៃស្នូល បណ្តាញ ធនធាន ចំណាយ និងប្រភពចំណូល។",
        )

    elif key == "marketing_strategy":
        structured = marketing
        narrative = t(
            f"Marketing for {bname} ({dom['label_en']}) prioritizes Facebook, TikTok, Telegram, and referral/loyalty loops in {prov}, strictly aligned with the planned launch ({cur} {marketing['budget_alignment']['launch_marketing_budget']:,.2f}) and monthly ({cur} {marketing['budget_alignment']['monthly_marketing_budget']:,.2f}) marketing budgets.",
            f"យុទ្ធសាស្ត្រទីផ្សារសម្រាប់ {bname} ({dom['label_km']}) ផ្តោតលើ Facebook, TikTok, Telegram និងកម្មវិធីណែនាំអតិថិជននៅ{market['province_kh']} ដោយស្ថិតក្នុងថវិកាផ្សព្វផ្សាយប្រចាំខែ {cur} {marketing['budget_alignment']['monthly_marketing_budget']:,.2f}។",
        )

    elif key == "operational_plan":
        structured = {
            "domain_workflow": dom["ops_workflow"],
            "opening_hours": d.get("schedule") or (f"Approx. {d['working_hours_per_week']:g} hours/week owner commitment" if d.get("working_hours_per_week") else "Align operating hours to verified local peak demand"),
            "equipment_owned": d.get("existing_equipment") or [],
            "procurement_requirements": suppliers["procurement_requirements"],
            "supplier_candidates_summary": {
                "moc_candidates": len(suppliers["directory_candidates"]["MoC"]),
                "osm_candidates": len(suppliers["directory_candidates"]["OSM"]),
                "quoted_items": len(suppliers["quotation_worksheet"]),
                "total_quoted_cost": suppliers["total_quoted_procurement_cost"],
            },
            "quality_control": dom["qc_items"],
        }
        narrative = t(
            f"{dom['ops_workflow']} Team size: {d.get('team_size', 1)}, premises: {d.get('available_premises') or 'unspecified'}, supported by documented supplier requirements and quality-control checks.",
            f"ផែនការប្រតិបត្តិការសម្រាប់{dom['label_km']} ត្រូវបានរៀបចំសម្រាប់ក្រុមការងារ {d.get('team_size', 1)} នាក់ និងទីតាំង {d.get('available_premises') or 'មិនទាន់កំណត់'} ដោយមានបញ្ជីត្រួតពិនិត្យគុណភាព និងអ្នកផ្គត់ផ្គង់ច្បាស់លាស់។",
        )

    elif key == "organization_management":
        fa = d.get("financial_assumptions") or {}
        structured = {
            "owner_responsibilities": ["Daily cash-flow & bookkeeping control", "Supplier negotiation & inventory control", f"{dom['label_en']} quality assurance & customer care"],
            "team_size": d.get("team_size", 1),
            "owner_experience_years": d.get("experience_years"),
            "owner_skills": d.get("skills") or [],
            "training_requirements": ["Basic bookkeeping & break-even tracking", f"{dom['label_en']} SOP consistency", "Customer service & complaint handling"],
            "monthly_salary_assumption": float(fa.get("salaries") or 0),
            "currency": cur,
        }
        narrative = t(
            f"Led by the founder (team size: {d.get('team_size', 1)}, experience: {d.get('experience_years') if d.get('experience_years') is not None else 'unspecified'} yrs, monthly salary assumption: {cur} {float(fa.get('salaries') or 0):,.2f}). Additional hiring should wait until monthly break-even is sustained.",
            f"ដឹកនាំដោយស្ថាបនិក (សមាជិកក្រុម៖ {d.get('team_size', 1)} នាក់ · ប្រាក់ខែប្រចាំខែសន្មត៖ {cur} {float(fa.get('salaries') or 0):,.2f})។ ការជួលបុគ្គលិកបន្ថែមគួរធ្វើឡើងបន្ទាប់ពីសម្រេចចំណុចរួចថ្លៃដើមជាប់លាប់។",
        )

    elif key == "financial_plan":
        structured = financial
        if fin_ok:
            cap = financial["capital_summary"]
            base = financial["scenarios"]["base"]
            narrative = t(
                f"Deterministic Decimal calculations ({financial['evidence_status']}): Startup capital {cur} {cap['total_startup_investment']:,.2f}, "
                f"working capital ({cap['working_capital_months']}m) {cur} {cap['working_capital_reserve']:,.2f}, total required {cur} {cap['total_required_capital']:,.2f}, "
                f"funding gap {cur} {cap['funding_gap']:,.2f}. Base 12-month revenue {cur} {base['annual_revenue']:,.2f}, "
                f"operating profit {cur} {base['annual_operating_profit']:,.2f}, Month-12 closing cash {cur} {base['ending_cash_month_12']:,.2f} "
                f"(reconciled: {base['cash_flow_reconciled']}). All scenarios are illustrative deterministic math, NOT profitability forecasts.",
                f"ការគណនាហិរញ្ញវត្ថុជាក់លាក់ ({financial['evidence_status']})៖ ដើមទុនចាប់ផ្តើម {cur} {cap['total_startup_investment']:,.2f} "
                f"ដើមទុនបង្វិល {cur} {cap['working_capital_reserve']:,.2f} ទុនត្រូវការសរុប {cur} {cap['total_required_capital']:,.2f} "
                f"កង្វះដើមទុន {cur} {cap['funding_gap']:,.2f}។ ចំណូលពីការលក់ ១២ ខែ {cur} {base['annual_revenue']:,.2f} "
                f"ប្រាក់ចំណេញពីប្រតិបត្តិការ {cur} {base['annual_operating_profit']:,.2f} និងលំហូរសាច់ប្រាក់ចុងខែទី១២ {cur} {base['ending_cash_month_12']:,.2f}។",
            )
        else:
            narrative = t(
                "Financial projections cannot be calculated yet because investment budget or cost/product assumptions are missing. Enter assumptions to unlock reconciled 12-month projections and stress tests.",
                "មិនទាន់អាចគណនាផែនការហិរញ្ញវត្ថុបានទេ ព្រោះខ្វះដើមទុនចាប់ផ្តើម ឬការសន្មតចំណាយ/ផលិតផល។ សូមបញ្ចូលការសន្មតដើម្បីគណនាលំហូរសាច់ប្រាក់ ១២ ខែ។",
            )

    elif key == "risk_management":
        risk_items = [
            {"category": "Financial Risk", "detail": f"Revenue below break-even or cash shortage under -20%/-30% stress for {dom['label_en']}.", "mitigation": "Protect emergency reserve separately; keep fixed rent/payroll lean; monitor weekly cash."},
            {"category": "Market & Demand Risk", "detail": "No validated customer survey confirms demand at assumed daily sales.", "mitigation": "Run 20–30 buyer interviews and a low-cost trial launch before long-term commitments."},
            {"category": "Operational Risk", "detail": f"Quality inconsistency, stockouts, or schedule overload in {dom['label_en'].lower()} operations.", "mitigation": "Follow daily quality-control checklists and align opening hours to team capacity."},
            {"category": "Supplier Risk", "detail": "Single-vendor dependency or raw-material/part price increases.", "mitigation": "Obtain at least 3 written supplier quotations and maintain backup vendors."},
            {"category": "Location Risk", "detail": "Unverified micro-location foot traffic or unmapped local competitors.", "mitigation": "Observe physical site traffic across peak/off-peak hours before paying deposits."},
        ]
        structured = {"risks": risk_items, "stress_summary": financial.get("stress_tests") if fin_ok else None}
        narrative = t(
            f"Five risk domains tailored to {dom['label_en']} (financial, market demand, operational, supplier, and location) are paired with concrete pre-launch mitigations and 9 deterministic stress scenarios.",
            f"ការគ្រប់គ្រងហានិភ័យទាំង ៥ ផ្នែកសម្រាប់{dom['label_km']} (ហិរញ្ញវត្ថុ ទីផ្សារ ប្រតិបត្តិការ អ្នកផ្គត់ផ្គង់ និងទីតាំង) ត្រូវបានភ្ជាប់ជាមួយវិធានការកាត់បន្ថយហានិភ័យ និងការសាកល្បងភាពធន់ហិរញ្ញវត្ថុ ៩ ករណី។",
        )

    elif key == "implementation_roadmap":
        structured = roadmap
        narrative = t(
            f"Actionable 90-day roadmap for {bname} spans {roadmap['total_tasks']} structured tasks across First 30 Days, Days 31–60, and Days 61–90, plus 6-month/12-month milestones and an official regulatory verification checklist.",
            f"ផែនទីសកម្មភាព ៩០ ថ្ងៃសម្រាប់ {bname} មានភារកិច្ចចំនួន {roadmap['total_tasks']} បែងចែកជា ៣០ ថ្ងៃដំបូង ថ្ងៃទី ៣១–៦០ និងថ្ងៃទី ៦១–៩០ ព្រមទាំងបញ្ជីផ្ទៀងផ្ទាត់ផ្លូវច្បាប់ផ្លូវការ។",
        )

    elif key == "conclusion":
        feas = (
            "CAPITAL_ELIGIBLE_UNDER_ASSUMPTIONS"
            if fin_ok and financial["capital_summary"]["affordable"]
            else "FUNDING_GAP_OR_INCOMPLETE"
        )
        structured = {
            "feasibility_screening": feas,
            "is_preliminary_plan": is_prelim,
            "epistemic_summary": epistemic,
            "recommended_preparation_steps": epistemic["what_entrepreneur_should_do_next"],
            "missing_information_to_validate": project["completeness"]["missing"],
            "disclaimer": "This business plan is a decision-support screening document, NOT independently validated investment advice or a profitability guarantee.",
        }
        narrative = t(
            f"Screening status for {bname}: {feas}. Before committing capital, validate customer willingness to pay, confirm written supplier quotes, and verify registration/tax obligations directly with Cambodian authorities.",
            f"ស្ថានភាពវិភាគបឋមសម្រាប់ {bname}៖ {feas}។ មុនវិនិយោគដើមទុនចាប់ផ្តើម សូមផ្ទៀងផ្ទាត់តម្រូវការអតិថិជនគោលដៅ តម្លៃអ្នកផ្គត់ផ្គង់ពិត និងលក្ខខណ្ឌចុះបញ្ជីផ្លូវការជាមុនសិន។",
        )

    elif key == "references_assumptions":
        structured = {
            "data_sources": [
                "Cambodia Economic Census 2022 (NIS Cambodia — provincial establishment counts)",
                "Ministry of Commerce (MoC) Business Registry Snapshot (30,874 companies; zero GPS; operating status unverified)",
                "OpenStreetMap Cambodia Extract (2026-12-18; 18,134 mapped features; © OpenStreetMap contributors, ODbL)",
                "World Bank Cambodia ISBS 2024 (1,448 existing-firm operating interviews; separate from startup costs)",
            ],
            "rag_evidence_citations": [
                {"id": h["id"], "source": h["source_label"], "status": h["evidence_status"], "score": h["score"]}
                for h in rag_hits
            ],
            "financial_evidence_status": financial.get("evidence_status", "UNAVAILABLE"),
            "missing_fields": project["completeness"]["missing"],
            "epistemic_summary": epistemic,
            "model_limitations": [
                "Startup profitability prediction is intentionally disabled (Leave-One-City-Out ROC-AUC 0.1535).",
                "All financial scenarios are deterministic Decimal computations from user-provided or simulated inputs.",
                "SmartRobor AI never fabricates GPS coordinates, market size, supplier contacts, or legal requirements.",
            ],
        }
        narrative = t(
            "All quantitative claims trace to verified local datasets (Economic Census 2022, MoC snapshot, OpenStreetMap ODbL) or explicit user/simulated assumptions. Startup profitability prediction remains disabled.",
            "ទិន្នន័យទាំងអស់មានប្រភពច្បាស់លាស់ (ជំរឿនសេដ្ឋកិច្ច ២០២២ បញ្ជី MoC និង OSM) ឬការសន្មតរបស់អ្នកប្រើប្រាស់។ ការព្យាករណ៍ប្រាក់ចំណេញអាជីវកម្មថ្មីនៅតែបិទ។",
        )

    gen = generate_grounded_narrative(
        section_title=title,
        language=lang,
        deterministic_draft=narrative,
        context_facts=f"Business={bname} ({dom['label_en']}), Category={cat}, Province={prov}, Type={d['business_type']}, Premises={d.get('available_premises')}, Currency={cur}, FinancialStatus={financial.get('status')}",
        allowed_numbers=allowed_nums,
        use_llm=use_llm and llm_eligible,
        extra_instruction=extra_instruction,
        owner_id=str(project.get("owner_id") or "anonymous"),
        project_id=str(project.get("id") or ""),
        project_version=int(project.get("version") or 0),
    )

    return {
        "key": key,
        "title": title,
        "title_en": title_en,
        "title_km": title_km,
        "language": lang,
        "narrative": gen["text"],
        "structured": structured,
        "edited_manually": False,
        "provider": gen["provider"],
        "model": gen["model"],
        "generation_mode": gen["generation_mode"],
        "fallback_reason": gen["fallback_reason"],
        "cache_hit": gen.get("cache_hit", False),
        "failed_attempts": gen.get("failed_attempts", 0),
        "latency_ms": gen["latency_ms"],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def generate_full_business_plan(
    project: dict,
    *,
    language: str | None = None,
    use_llm: bool = False,
    preserve_manual_edits: bool = True,
    on_stage: Callable[[str, int, float | None], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> dict:
    """Compute all deterministic artifacts and generate all 17 structured JSON sections with real stage events."""
    t0 = time.perf_counter()

    def _emit(stage_idx: int, pct: int, ts: float | None = None):
        if cancel_event is not None and cancel_event.is_set():
            raise RuntimeError("Generation job cancelled by user")
        if on_stage is not None:
            on_stage(PROGRESS_STAGES[stage_idx], pct, (time.perf_counter() - ts) * 1000 if ts else None)

    # Stage 1: Preparing business information
    s_ts = time.perf_counter()
    d = project["data"]
    lang = language or d.get("preferred_language", "en")
    _emit(0, 12, s_ts)

    # Stage 2: Retrieving market evidence
    s_ts = time.perf_counter()
    market = analyze_market_and_competitors(d)
    suppliers = build_supplier_plan(d)
    rag_hits = retrieve_grounding_evidence(f"{d['business_category']} {d['province']} startup financial risk", province=d["province"], k=4)
    _emit(1, 28, s_ts)

    # Stage 3: Calculating financial projections
    s_ts = time.perf_counter()
    financial = compute_financial_plan(d)
    _emit(2, 44, s_ts)

    # Stage 4: Generating business strategy
    s_ts = time.perf_counter()
    canvas = project.get("canvas") or generate_canvas(d, financial=financial, lang=lang)
    swot = project.get("swot") or generate_swot(d, financial=financial, market=market, suppliers=suppliers)
    marketing = generate_marketing_strategy(d, financial=financial, lang=lang)
    roadmap = project.get("roadmap") or generate_roadmap(d, financial=financial)
    _emit(3, 60, s_ts)

    # Stage 5: Preparing Khmer or English content
    s_ts = time.perf_counter()
    existing_sections = (project.get("plan") or {}).get("sections", {})
    sections: dict[str, dict] = {}
    llm_count = 0
    det_count = 0
    fallback_count = 0
    cached_count = 0
    failed_attempts = 0
    models_used: set[str] = set()

    for key in SECTION_KEYS:
        if cancel_event is not None and cancel_event.is_set():
            raise RuntimeError("Generation job cancelled by user")
        if preserve_manual_edits and key in existing_sections and existing_sections[key].get("edited_manually"):
            sections[key] = existing_sections[key]
            continue
        sec = _build_section_payload(
            key, project, financial, market, suppliers, canvas, swot, marketing, roadmap, rag_hits, lang, use_llm
        )
        sections[key] = sec
        failed_attempts += int(sec.get("failed_attempts") or 0)
        if sec.get("cache_hit"):
            cached_count += 1
        if sec["generation_mode"] == "llm":
            llm_count += 1
            if sec.get("model"):
                models_used.add(sec["model"])
        else:
            det_count += 1
            if use_llm and sec.get("fallback_reason") not in (None, "llm_not_requested"):
                fallback_count += 1
    _emit(4, 84, s_ts)

    # Stage 6: Validating financial consistency
    s_ts = time.perf_counter()
    fin_reconciled = (
        all(financial["scenarios"][sc]["cash_flow_reconciled"] for sc in ("conservative", "base", "optimistic"))
        if financial.get("status") == "COMPUTED"
        else None
    )
    _emit(5, 94, s_ts)

    # Stage 7: Finalizing business plan
    s_ts = time.perf_counter()
    plan = {
        "engine_version": "7.1",
        "language": lang,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generation_time_ms": round((time.perf_counter() - t0) * 1000, 1),
        "is_preliminary": project["completeness"]["completeness_pct"] < 80 or financial.get("status") != "COMPUTED",
        "financial_reconciled": fin_reconciled,
        "section_order": list(SECTION_KEYS),
        "section_count": len(sections),
        "missing_information": project["completeness"]["missing"],
        "epistemic_summary": _build_epistemic_summary(project, financial, market),
        "generation_attribution": {
            "total_sections": len(sections),
            "llm_sections": llm_count,
            "deterministic_sections": det_count,
            "fallback_sections": fallback_count,
            "cached_sections": cached_count,
            "failed_attempts": failed_attempts,
            "manual_preserved_sections": len(sections) - llm_count - det_count,
            "models_used": sorted(models_used),
        },
        "sections": sections,
    }
    _emit(6, 100, s_ts)

    return {
        "plan": plan,
        "financial": financial,
        "market": market,
        "suppliers": suppliers,
        "canvas": canvas,
        "swot": swot,
        "marketing": marketing,
        "roadmap": roadmap,
    }


def regenerate_single_section(
    project: dict,
    section_key: str,
    *,
    language: str | None = None,
    use_llm: bool = False,
    instructions: str = "",
) -> dict:
    """Regenerate ONLY one requested section, preserving every other section (incl. manual edits)."""
    if section_key not in SECTION_KEYS:
        raise ValueError(f"Unknown section key: {section_key}. Valid keys: {list(SECTION_KEYS)}")
    d = project["data"]
    lang = language or d.get("preferred_language", "en")

    financial = project.get("financial") or compute_financial_plan(d)
    market = project.get("market") or analyze_market_and_competitors(d)
    suppliers = project.get("suppliers") or build_supplier_plan(d)
    canvas = generate_canvas(d, financial=financial, lang=lang) if section_key == "business_model_canvas" else (project.get("canvas") or generate_canvas(d, financial=financial, lang=lang))
    swot = generate_swot(d, financial=financial, market=market, suppliers=suppliers) if section_key == "swot_analysis" else (project.get("swot") or generate_swot(d, financial=financial, market=market, suppliers=suppliers))
    marketing = generate_marketing_strategy(d, financial=financial, lang=lang) if section_key == "marketing_strategy" else (project.get("marketing") or generate_marketing_strategy(d, financial=financial, lang=lang))
    roadmap = generate_roadmap(d, financial=financial) if section_key == "implementation_roadmap" else (project.get("roadmap") or generate_roadmap(d, financial=financial))
    rag_hits = retrieve_grounding_evidence(f"{d['business_category']} {d['province']} {section_key}", province=d["province"], k=4)

    new_sec = _build_section_payload(
        section_key, project, financial, market, suppliers, canvas, swot, marketing, roadmap, rag_hits, lang, use_llm, extra_instruction=instructions
    )

    plan = dict(project.get("plan") or {})
    sections = dict(plan.get("sections") or {})
    sections[section_key] = new_sec
    plan["sections"] = sections
    plan["section_order"] = list(SECTION_KEYS)
    plan["section_count"] = len(sections)
    plan["updated_at"] = datetime.now(timezone.utc).isoformat()

    out = {"plan": plan, "regenerated_section": new_sec}
    if section_key == "swot_analysis":
        out["swot"] = swot
    elif section_key == "business_model_canvas":
        out["canvas"] = canvas
    elif section_key == "marketing_strategy":
        out["marketing"] = marketing
    elif section_key == "implementation_roadmap":
        out["roadmap"] = roadmap
    return out
