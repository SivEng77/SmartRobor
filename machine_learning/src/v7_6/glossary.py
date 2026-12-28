"""Phase 8: Reusable Bilingual Khmer–English Business & Financial Glossary (V7.6.0)."""

from __future__ import annotations

from typing import Any

BILINGUAL_FINANCIAL_GLOSSARY: dict[str, dict[str, str]] = {
    "investment_budget": {
        "en": "Total Investment Budget",
        "km": "ដើមទុនវិនិយោគសរុប",
        "formula": "Available Capital + Emergency Reserve",
        "definition_km": "ប្រាក់សរុបដែលអ្នកមានសម្រាប់ត្រៀមចាប់ផ្តើមអាជីវកម្ម មុនពេលដកប្រាក់បម្រុងគ្រាអាសន្ន។",
        "definition_en": "Total personal capital available before setting aside your protected emergency reserve.",
    },
    "emergency_reserve": {
        "en": "Emergency Reserve",
        "km": "ប្រាក់បម្រុងគ្រាអាសន្ន",
        "formula": "Protected Personal Buffer (Never Invested)",
        "definition_km": "ប្រាក់ផ្ទាល់ខ្លួនដែលត្រូវរក្សាទុកដាច់ដោយឡែក មិនយកទៅប្រើក្នុងអាជីវកម្ម ដើម្បីការពារហានិភ័យគ្រួសារ។",
        "definition_en": "Personal safety buffer kept strictly separate from business spending.",
    },
    "available_capital": {
        "en": "Available Investment Capital",
        "km": "ដើមទុនដែលអាចប្រើប្រាស់បាន",
        "formula": "Total Investment Budget - Emergency Reserve",
        "definition_km": "ប្រាក់ដែលនៅសល់ក្រោយដកប្រាក់បម្រុងគ្រាអាសន្ន (ដើមទុនសរុប − ប្រាក់បម្រុង)។",
        "definition_en": "Investable capital after protecting emergency reserve (total budget minus reserve).",
    },
    "working_capital": {
        "en": "Working Capital",
        "km": "ទុនបង្វិលប្រតិបត្តិការ",
        "formula": "Monthly Fixed Operating Expenses × Operating Buffer Months",
        "definition_km": "សាច់ប្រាក់បម្រុងសម្រាប់បង់ចំណាយប្រចាំខែ (ថ្លៃជួល ភ្លើង ទឹក ប្រាក់ខែ) ក្នុងរយៈពេលប៉ុន្មានខែដំបូង។",
        "definition_en": "Cash buffer covering initial months of fixed operating expenses while sales ramp up.",
    },
    "revenue": {
        "en": "Monthly Revenue (Sales)",
        "km": "ចំណូលលក់ប្រចាំខែ",
        "formula": "Unit Selling Price × Daily Sales Volume × Operating Days/Month",
        "definition_km": "ប្រាក់សរុបដែលទទួលបានពីការលក់ មុនពេលដកថ្លៃដើមទំនិញ និងចំណាយប្រចាំខែ (ខុសពីប្រាក់ចំណេញ)។",
        "definition_en": "Total sales inflow before subtracting variable and fixed expenses (NOT profit).",
    },
    "gross_profit": {
        "en": "Gross Profit",
        "km": "ប្រាក់ចំណេញដុល",
        "formula": "Revenue - Direct Cost of Goods Sold (COGS)",
        "definition_km": "ចំណូលលក់ ដក ថ្លៃដើមផលិតផលផ្ទាល់ (COGS)។",
        "definition_en": "Revenue minus direct variable cost of goods sold.",
    },
    "net_operating_profit": {
        "en": "Net Operating Profit",
        "km": "ប្រាក់ចំណេញប្រតិបត្តិការសុទ្ធ",
        "formula": "Gross Profit - Monthly Fixed Operating Expenses",
        "definition_km": "ប្រាក់ចំណេញដុល ដក ចំណាយថេរប្រចាំខែទាំងអស់ (ថ្លៃជួល ប្រាក់ខែ ភ្លើង ទឹក)។",
        "definition_en": "Gross profit minus all monthly fixed operating expenses.",
    },
    "break_even": {
        "en": "Break-Even Point",
        "km": "ចំណុចរួចថ្លៃដើម",
        "formula": "Monthly Fixed Costs / Contribution Margin Ratio",
        "definition_km": "កម្រិតការលក់អប្បបរមាដែលចំណូលស្មើចំណាយ (មិនចំណេញ និងមិនខាត)។",
        "definition_en": "Minimum sales volume or revenue required to cover all fixed and variable costs.",
    },
    "payback_period": {
        "en": "Payback Period",
        "km": "រយៈពេលរួចដើម",
        "formula": "Total Required Capital / Monthly Positive Operating Profit",
        "definition_km": "ចំនួនខែប៉ាន់ស្មានដើម្បីទទួលបានដើមទុនចាប់ផ្តើមមកវិញ (មិនអាចកំណត់បានទេបើប្រតិបត្តិការខាត)។",
        "definition_en": "Estimated months for positive operating cash flow to recover initial capital (undefined if cash flow <= 0).",
    },
    "cash_runway": {
        "en": "Cash Runway",
        "km": "រយៈពេលទ្រាំទ្រសាច់ប្រាក់",
        "formula": "Available Working Cash / Monthly Fixed Operating Expenses",
        "definition_km": "ចំនួនខែដែលអាជីវកម្មអាចទ្រាំទ្រចំណាយថេរបាន ទោះបីមិនទាន់មានចំណូលលក់ក៏ដោយ។",
        "definition_en": "Months the business can survive fixed overhead with zero revenue using operating cash.",
    },
    "roi": {
        "en": "Simple Return on Investment (ROI)",
        "km": "អត្រាផលចំណេញលើដើមទុន (ROI)",
        "formula": "(Annualized Operating Profit / Total Required Capital) × 100%",
        "definition_km": "សមាមាត្រប្រាក់ចំណេញប្រតិបត្តិការប្រចាំឆ្នាំធៀបនឹងដើមទុនត្រូវការសរុប (គណនាតាមការសន្មត មិនមែនការធានាទេ)។",
        "definition_en": "Annualized modeled operating profit divided by required capital (scenario metric, not a guarantee).",
    },
}

_GLOSSARY_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("working_capital", ("working capital", "ទុនបង្វិល")),
    ("emergency_reserve", ("emergency reserve", "ប្រាក់បម្រុង")),
    ("break_even", ("break-even", "break even", "ចំណុចរួចដើម", "ចំណុចរួចថ្លៃដើម", "រួចថ្លៃដើម")),
    ("payback_period", ("payback", "រយៈពេលរួចដើម")),
    ("cash_runway", ("cash runway", "ទ្រាំទ្រសាច់ប្រាក់", "cash flow", "លំហូរសាច់ប្រាក់")),
    ("gross_profit", ("gross profit", "ប្រាក់ចំណេញដុល")),
    ("net_operating_profit", ("operating profit", "net profit", "ប្រាក់ចំណេញប្រតិបត្តិការ", "ប្រាក់ចំណេញសុទ្ធ")),
    ("roi", ("return on investment", "roi", "អត្រាផលចំណេញ")),
    ("available_capital", ("available capital", "ដើមទុនដែលអាចប្រើ")),
    ("investment_budget", ("investment budget", "ដើមទុនវិនិយោគ")),
    ("revenue", ("revenue", "ចំណូលលក់")),
]


def lookup_glossary_term(term_or_query: str) -> dict[str, Any] | None:
    low = term_or_query.strip().casefold()
    if low in BILINGUAL_FINANCIAL_GLOSSARY:
        return BILINGUAL_FINANCIAL_GLOSSARY[low]
    for key, kws in _GLOSSARY_KEYWORDS:
        if any(k in low for k in kws):
            return BILINGUAL_FINANCIAL_GLOSSARY[key]
    return None
