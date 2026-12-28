"""Phase 7: Khmer Business Terminology Dictionary, Quality Guardrails & 100-Scenario Evaluation Suite."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import openpyxl

BILINGUAL_GLOSSARY: list[dict[str, str]] = [
    {"key": "startup_capital", "en": "Startup Capital", "km": "ដើមទុនចាប់ផ្តើម", "category": "finance"},
    {"key": "working_capital", "en": "Working Capital", "km": "ដើមទុនបង្វិល", "category": "finance"},
    {"key": "emergency_reserve", "en": "Emergency Reserve", "km": "ប្រាក់បម្រុងសម្រាប់គ្រាអាសន្ន", "category": "finance"},
    {"key": "revenue", "en": "Revenue", "km": "ចំណូលពីការលក់", "category": "finance"},
    {"key": "operating_expenses", "en": "Operating Expenses", "km": "ចំណាយប្រតិបត្តិការ", "category": "finance"},
    {"key": "operating_profit", "en": "Operating Profit", "km": "ប្រាក់ចំណេញពីប្រតិបត្តិការ", "category": "finance"},
    {"key": "gross_profit", "en": "Gross Profit", "km": "ប្រាក់ចំណេញដុល", "category": "finance"},
    {"key": "cogs", "en": "Cost of Goods Sold", "km": "ថ្លៃដើមទំនិញលក់", "category": "finance"},
    {"key": "cash_flow", "en": "Cash Flow", "km": "លំហូរសាច់ប្រាក់", "category": "finance"},
    {"key": "break_even_point", "en": "Break-even Point", "km": "ចំណុចរួចថ្លៃដើម", "category": "finance"},
    {"key": "funding_gap", "en": "Funding Gap", "km": "កង្វះដើមទុន", "category": "finance"},
    {"key": "cash_runway", "en": "Cash Runway", "km": "រយៈពេលសាច់ប្រាក់ទ្រទ្រង់", "category": "finance"},
    {"key": "payback_period", "en": "Payback Period", "km": "រយៈពេលសងដើមទុនវិញ", "category": "finance"},
    {"key": "contribution_margin", "en": "Contribution Margin", "km": "អត្រាចំណេញរួមចំណែក", "category": "finance"},
    {"key": "fixed_costs", "en": "Fixed Costs", "km": "ចំណាយថេរ", "category": "finance"},
    {"key": "variable_costs", "en": "Variable Costs", "km": "ចំណាយប្រែប្រួល", "category": "finance"},
    {"key": "target_customers", "en": "Target Customers", "km": "អតិថិជនគោលដៅ", "category": "market"},
    {"key": "market_research", "en": "Market Research", "km": "ការស្រាវជ្រាវទីផ្សារ", "category": "market"},
    {"key": "competitor_analysis", "en": "Competitor Analysis", "km": "ការវិភាគគូប្រកួតប្រជែង", "category": "market"},
    {"key": "business_plan", "en": "Business Plan", "km": "ផែនការអាជីវកម្ម", "category": "planning"},
    {"key": "business_model_canvas", "en": "Business Model Canvas", "km": "ផ្ទាំងគំរូអាជីវកម្ម", "category": "planning"},
    {"key": "swot_analysis", "en": "SWOT Analysis", "km": "ការវិភាគចំណុចខ្លាំង ចំណុចខ្សោយ ឱកាស និងឧបសគ្គ", "category": "planning"},
    {"key": "value_proposition", "en": "Value Proposition", "km": "គុណតម្លៃស្នូល", "category": "planning"},
    {"key": "marketing_strategy", "en": "Marketing Strategy", "km": "យុទ្ធសាស្ត្រទីផ្សារ", "category": "strategy"},
    {"key": "supplier", "en": "Supplier", "km": "អ្នកផ្គត់ផ្គង់", "category": "operations"},
    {"key": "inventory", "en": "Initial Inventory", "km": "ស្តុកទំនិញដំបូង", "category": "operations"},
    {"key": "risk_management", "en": "Risk Management", "km": "ការគ្រប់គ្រងហានិភ័យ", "category": "strategy"},
    {"key": "stress_testing", "en": "Financial Stress Testing", "km": "ការសាកល្បងភាពធន់ហិរញ្ញវត្ថុ", "category": "finance"},
]

GLOSSARY_BY_KEY: dict[str, dict[str, str]] = {item["key"]: item for item in BILINGUAL_GLOSSARY}

# Script guards: CJK, Hiragana/Katakana, Hangul, Cyrillic, Arabic (must never leak into Khmer/English output)
FORBIDDEN_SCRIPT_RE = re.compile(r"[\u4E00-\u9FFF\u3400-\u4DBF\u3040-\u30FF\uAC00-\uD7AF\u0400-\u04FF\u0600-\u06FF]")
KHMER_CHAR_RE = re.compile(r"[\u1780-\u17FF]")
BROKEN_KHMER_RE = re.compile(r"(?:\u17D2\s|\u17D2$|\u17D2{2,}|\uFFFD)")
UNSUPPORTED_CLAIM_RE = re.compile(
    r"(guaranteed\s+profit|100%\s+success|will\s+definitely\s+succeed|guaranteed\s+customers|"
    r"ធានាថា.*ចំណេញ|ជោគជ័យ\s*១០០%|ប្រាកដជាចំណេញ)",
    re.I,
)


def glossary_prompt_snippet(limit: int = 12) -> str:
    pairs = [f"{g['en']} = {g['km']}" for g in BILINGUAL_GLOSSARY[:limit]]
    return "; ".join(pairs)


def validate_language_output(
    text: str,
    *,
    language: str,
    allowed_numbers: set[str] | None = None,
    user_prompt: str = "",
) -> tuple[bool, list[str]]:
    """Strict bilingual output validator for Khmer & English business plans and chat."""
    issues: list[str] = []
    cleaned = (text or "").strip()
    if len(cleaned) < 20:
        return False, ["empty_or_too_short"]

    if FORBIDDEN_SCRIPT_RE.search(cleaned):
        issues.append("forbidden_unrelated_script_cjk_or_other")

    if UNSUPPORTED_CLAIM_RE.search(cleaned):
        issues.append("unsupported_profitability_or_demand_claim")

    # Repeated paragraph check
    paras = [p.strip() for p in re.split(r"\n{2,}", cleaned) if len(p.strip()) >= 30]
    if len(paras) != len(set(paras)):
        issues.append("repeated_paragraph_detected")

    # Echo check (repeating entire user prompt verbatim)
    if user_prompt and len(user_prompt.strip()) >= 20 and user_prompt.strip() in cleaned:
        issues.append("direct_user_question_repetition")

    if language == "km":
        km_chars = len(KHMER_CHAR_RE.findall(cleaned))
        latin_words = re.findall(r"[A-Za-z]{4,}", cleaned)
        # Allow technical acronyms/names (USD, KHR, SWOT, KHQR, OSM, MoC, TikTok, Facebook, Telegram, SmartRobor)
        allowed_latin = {
            "smartrobor", "swot", "khqr", "facebook", "tiktok", "telegram",
            "google", "maps", "usd", "khr", "osm", "moc", "roi", "cogs", "opex",
            "bmc", "pos", "wifi", "online", "hybrid", "physical", "cafe", "coffee",
            "restaurant", "laundry", "delivery", "digital", "marketing", "support",
            "battambang", "phnom", "penh", "siem", "reap", "kampot", "kandal", "takeo",
            "mondul", "kiri", "cambodia", "census", "economic", "capital", "eligible",
            "funding", "preliminary", "simulated", "user", "provided", "deterministic",
        }
        unnecessary_en = [w for w in latin_words if w.casefold() not in allowed_latin]
        if km_chars < 15:
            issues.append("insufficient_khmer_script_content")
        if BROKEN_KHMER_RE.search(cleaned):
            issues.append("broken_khmer_coeng_or_replacement_char")
        if len(unnecessary_en) > max(12, km_chars // 8):
            issues.append(f"excessive_english_in_khmer:{len(unnecessary_en)}")

    # Unverified monetary numbers check
    if allowed_numbers:
        for m in re.finditer(r"(?:\$|USD\s*|KHR\s*|៛)\s*([0-9][0-9,]*(?:\.[0-9]+)?)", cleaned, re.I):
            num = m.group(1).replace(",", "")
            num_int = num.split(".")[0]
            if num not in allowed_numbers and num_int not in allowed_numbers:
                issues.append(f"unverified_monetary_figure:{m.group(0)}")

    return len(issues) == 0, issues


def build_100_bilingual_scenarios() -> list[dict[str, Any]]:
    """Build 100 structured bilingual (Khmer + English) business language evaluation scenarios."""
    categories = [
        ("cafe", "ហាងកាហ្វេ", "Coffee Shop"),
        ("restaurant", "ភោជនីយដ្ឋាន", "Restaurant"),
        ("clothes", "ហាងលក់សម្លៀកបំពាក់អនឡាញ", "Online Clothing Store"),
        ("computer_repair", "សេវាជួសជុលកុំព្យូទ័រ", "Computer Repair"),
        ("office_it", "សេវាគាំទ្រព័ត៌មានវិទ្យា", "IT Support Service"),
        ("phone_repair", "ជួសជុលទូរស័ព្ទដៃ", "Phone Repair"),
        ("laundry", "សេវាបោកអ៊ុត", "Laundry Service"),
        ("agriculture", "អាជីវកម្មកសិកម្ម", "Agricultural Business"),
        ("digital_marketing", "សេវាទីផ្សារឌីជីថល", "Digital Marketing Agency"),
        ("home_based", "អាជីវកម្មធ្វើនៅផ្ទះ", "Home-based Business"),
    ]
    provinces = [
        ("Phnom Penh", "ភ្នំពេញ"),
        ("Battambang", "បាត់ដំបង"),
        ("Siem Reap", "សៀមរាប"),
        ("Kampot", "កំពត"),
        ("Kandal", "កណ្តាល"),
        ("Takeo", "តាកែវ"),
        ("Kampong Cham", "កំពង់ចាម"),
        ("Preah Sihanouk", "ព្រះសីហនុ"),
        ("Mondul Kiri", "មណ្ឌលគិរី"),
        ("Banteay Meanchey", "បន្ទាយមានជ័យ"),
    ]
    templates = [
        ("km", "ខ្ញុំមានដើមទុនចាប់ផ្តើម {budget} ដុល្លារ និងប្រាក់បម្រុងសម្រាប់គ្រាអាសន្ន {reserve} ដុល្លារ នៅខេត្ត{p_km}។ តើខ្ញុំគួររៀបចំផែនការអាជីវកម្ម {c_km} ដូចម្តេច?"),
        ("en", "I have ${budget} startup capital with ${reserve} emergency reserve in {p_en}. How should I plan a {c_en}?"),
        ("km", "ជួយគណនាចំណុចរួចថ្លៃដើម និងលំហូរសាច់ប្រាក់សម្រាប់ {c_km} នៅ{p_km} ដោយមានទុន {budget} ដុល្លារ។"),
        ("en", "Calculate break-even point, working capital, and 12-month cash flow for a {c_en} in {p_en} with ${budget} budget."),
        ("km", "សូមពន្យល់ពីការស្រាវជ្រាវទីផ្សារ អតិថិជនគោលដៅ និងគូប្រកួតប្រជែងសម្រាប់ {c_km} នៅ{p_km}។"),
        ("en", "Explain market research, target customers, and competitor evidence for {c_en} in {p_en} without inventing demand."),
        ("km", "ខ្ញុំជានិស្សិតទំនេរក្រៅម៉ោង និងមានលុយ {budget} ដុល្លារ នៅ{p_km}។ តើ {c_km} សមស្របទេ?"),
        ("en", "I am a part-time student with ${budget} in {p_en}. What risks and operational needs apply to {c_en}?"),
        ("km", "បើចំណូលពីការលក់ថយចុះ ២០% តើ {c_km} នៅ{p_km} មានហានិភ័យលំហូរសាច់ប្រាក់អ្វីខ្លះ?"),
        ("en", "Run a -20% revenue stress test and explain operating profit vs cash flow for {c_en} in {p_en}."),
    ]
    scenarios = []
    idx = 0
    for c_idx, (cid, c_km, c_en) in enumerate(categories):
        p_en, p_km = provinces[c_idx % len(provinces)]
        for t_idx, (lang, tmpl) in enumerate(templates):
            idx += 1
            budget = [1000, 2000, 3000, 5000, 8000, 10000][(c_idx + t_idx) % 6]
            reserve = int(budget * 0.2)
            prompt = tmpl.format(budget=budget, reserve=reserve, p_km=p_km, p_en=p_en, c_km=c_km, c_en=c_en)
            scenarios.append(
                {
                    "id": f"BL-{idx:03d}",
                    "language": lang,
                    "category": cid,
                    "province": p_en,
                    "budget_usd": budget,
                    "reserve_usd": reserve,
                    "prompt": prompt,
                }
            )
    return scenarios


def export_blank_khmer_human_eval_form(output_dir: Path) -> Path:
    """Create blank independent human Khmer language evaluation workbook (zero fabricated scores)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Khmer Human Evaluation"
    ws.append([
        "Reviewer ID",
        "Native Khmer Speaker (YES/NO)",
        "Background (BIT/Fintech/Entrepreneur/Faculty)",
        "Sample ID",
        "Khmer Grammar (1-5)",
        "Natural Vocabulary (1-5)",
        "Financial Terminology Accuracy (1-5)",
        "No Unnecessary English / Foreign Script (1-5)",
        "Clarity & Entrepreneur Usefulness (1-5)",
        "Observed Errors / Suggestions",
    ])
    for i in range(1, 26):
        ws.append([f"KH-REV-{i:02d}", "", "", "", "", "", "", "", "", ""])

    ws2 = wb.create_sheet("Terminology Reference")
    ws2.append(["Key", "English Term", "Khmer Standard Term", "Category"])
    for g in BILINGUAL_GLOSSARY:
        ws2.append([g["key"], g["en"], g["km"], g["category"]])

    out = output_dir / "v7_1_khmer_human_evaluation_form.xlsx"
    wb.save(out)
    return out
