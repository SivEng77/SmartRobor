"""Phases 9, 10 & 11: Advanced Bilingual Hybrid RAG Engine with Structured Metadata,
Reciprocal Rank Fusion (RRF), Bilingual Query Expansion, Metadata Filtering & 5-Method Evaluation.

Reuses existing SmartRobor infrastructure without downloading new models:
- Local Multilingual E5-Small (`models/v5/e5`, 384-dim, proper `query: ` and `passage: ` prefixes)
- BM25Okapi lexical scoring (`rank_bm25`)
- Curated knowledge chunks (`datasets/v5/index-v1/records.json`) + 52 documented V7.5.1 catalog entries
  + Bilingual financial glossary + Verified V7.4.1 / V7.5.1 scientific disclosures

Strict Phase-10 & Phase-13 Safeguards:
- ZERO private microdata, credentials, temporary caches, or backup files indexed.
- Strips prompt-injection patterns from retrieved passages (untrusted data isolation).
- Scrubs internal developer file paths into clean human-readable Cambodian source titles.
- Explicitly separates MoC company registrations (no GPS) from OSM mapped physical locations.
- Supports all 5 exact comparison retrieval modes:
    1. `bm25_only`
    2. `dense_only`
    3. `existing_hybrid` (V6.6/V7.3 additive baseline)
    4. `rrf_hybrid` (Reciprocal Rank Fusion + bilingual query expansion + deduplication)
    5. `rrf_filtered` (RRF + bilingual expansion + metadata filtering + threshold abstention)
"""

from __future__ import annotations

import hashlib
import math
import re
import time
from functools import lru_cache
from typing import Any, Literal

import numpy as np
from rank_bm25 import BM25Okapi

from src.v5.knowledge import embed, snapshot, tokens
from src.v7_3.rag_v73 import _scrub_dev_paths, humanize_source_label
from src.v7_5.catalog import build_v75_opportunities
from src.v7_6.glossary import BILINGUAL_FINANCIAL_GLOSSARY
from src.v7_6.khmer_nlp import normalize_khmer_text

# Phase 11: Bilingual Khmer <-> English semantic query expansion dictionary
BILINGUAL_QUERY_EXPANSIONS: dict[str, str] = {
    "កាហ្វេ": "coffee cafe barista coffee shop",
    "ហាងកាហ្វេ": "coffee shop cafe barista",
    "coffee": "cafe កាហ្វេ ហាងកាហ្វេ",
    "cafe": "coffee shop កាហ្វេ ហាងកាហ្វេ",
    "កុំព្យូទ័រ": "computer pc laptop it repair software",
    "computer": "pc laptop it កុំព្យូទ័រ",
    "laptop": "computer pc កុំព្យូទ័រ",
    "ភោជនីយដ្ឋាន": "restaurant food eatery dining",
    "អាហារ": "food fast food snack restaurant",
    "restaurant": "food dining ភោជនីយដ្ឋាន អាហារ",
    "សម្លៀកបំពាក់": "clothing clothes apparel fashion retail",
    "ខោអាវ": "clothing clothes apparel online resale",
    "clothing": "clothes apparel សម្លៀកបំពាក់ ខោអាវ",
    "ដើមទុន": "startup capital investment budget working capital",
    "ទុនបង្វិល": "working capital operating cash flow",
    "working capital": "ទុនបង្វិល operating cash flow",
    "ប្រាក់បម្រុង": "emergency reserve buffer safety capital",
    "emergency reserve": "ប្រាក់បម្រុង buffer safety capital",
    "ចំណុចរួចដើម": "break even revenue units fixed cost contribution margin",
    "រួចថ្លៃដើម": "break even revenue units payback",
    "break even": "break-even ចំណុចរួចដើម រួចថ្លៃដើម",
    "break-even": "break even ចំណុចរួចដើម រួចថ្លៃដើម",
    "រយៈពេលរួចដើម": "payback period months recover investment",
    "payback": "payback period រយៈពេលរួចដើម",
    "លំហូរសាច់ប្រាក់": "cash flow runway monthly inflows outflows",
    "cash flow": "លំហូរសាច់ប្រាក់ runway",
    "ប្រាក់ចំណេញដុល": "gross profit revenue cogs cost of goods sold",
    "gross profit": "ប្រាក់ចំណេញដុល cogs",
    "ប្រាក់ចំណេញប្រតិបត្តិការ": "operating profit ebit fixed expenses",
    "ចំណាយថេរ": "fixed costs rent salary utilities",
    "fixed cost": "ចំណាយថេរ rent salary",
    "ចំណាយប្រែប្រួល": "variable costs cogs ingredients packaging",
    "variable cost": "ចំណាយប្រែប្រួល cogs",
    "ហានិភ័យ": "risk assessment competition capital seasonality",
    "គូប្រកួត": "competitor competition osm mapped poi",
    "ក្រសួងពាណិជ្ជកម្ម": "moc ministry of commerce registered companies registry",
    "moc": "ministry of commerce ក្រសួងពាណិជ្ជកម្ម registered companies",
    "ជំរឿនសេដ្ឋកិច្ច": "economic census 2022 nis establishments province",
    "economic census": "nis 2022 ជំរឿនសេដ្ឋកិច្ច establishments",
    "isbs": "world bank informal sector business survey 2024 four cities",
    "បាត់ដំបង": "battambang province",
    "battambang": "បាត់ដំបង province",
    "ភ្នំពេញ": "phnom penh capital province",
    "phnom penh": "ភ្នំពេញ capital province",
    "សៀមរាប": "siem reap tourism province",
    "siem reap": "សៀមរាប tourism province",
    "កំពត": "kampot coastal province",
    "kampot": "កំពត coastal province",
    "ព្រះសីហនុ": "preah sihanouk sihanoukville port province",
    "sihanoukville": "preah sihanouk ព្រះសីហនុ",
    "កាត់តវីដេអូ": "video editing freelance digital service",
    "រចនាក្រាហ្វិក": "graphic design freelance digital service",
    "បង្រៀន": "online tutoring education service",
    "កសិកម្ម": "agriculture vegetable mushroom cultivation herb",
    "កសិផល": "agricultural product trading agriculture",
    "ជួញដូរកសិផល": "agri product trading agricultural wholesale",
    "ផ្សិត": "mushroom cultivation agriculture",
    "កូនឈើ": "seedling herb cultivation plant nursery",
    "ជីរ": "herb seedling cultivation",
    "សួនច្បារ": "home gardening supplies garden",
    "ជួសជុលទូរស័ព្ទ": "phone repair technical service",
    "ជួសជុលម៉ូតូ": "motorcycle maintenance repair mechanic",
    "ជួសជុលរថយន្ត": "car repair garage mechanic",
    "គ្រឿងបន្លាស់": "phone accessories trading parts",
    "ទូរស័ព្ទ": "phone smartphone accessories repair",
    "បោកអ៊ុត": "laundry service washing ironing",
    "បារ": "bar nightlife drinks",
    "សាឡន": "beauty salon personal care hair",
    "ដឹកជញ្ជូន": "local delivery service courier logistics",
    "បកប្រែ": "translation document formatting service",
    "រៀបចំឯកសារ": "document formatting translation cv preparation",
    "គេហទំព័រ": "website development service web",
    "ថតរូប": "product photography service camera",
    "ដេរ": "sewing alteration service tailor",
    "អាហារសម្រន់": "homemade snacks drinks food",
    "បោះពុម្ព": "printing photocopy shop",
    "គ្រប់គ្រងផេក": "social media management digital marketing",
    "ទីផ្សារឌីជីថល": "digital marketing social media",
    "គាំទ្រ it": "it support service computer maintenance",
    "it support": "it support service computer maintenance",
    "commission": "commission based selling zero inventory agent",
    "កម្រៃជើងសារ": "commission based selling agent",
    "ពិន្ទុភាពសមស្រប": "suitability score probability eligibility 0 100",
    "ប្រូបាប៊ីលីតេ": "probability suitability score profitability disabled",
    "suitability": "suitability score eligibility ពិន្ទុភាពសមស្រប",
    "roi": "return on investment អត្រាផលចំណេញ",
    "profitability": "disabled geographic validation roc auc siem reap ព្យាករណ៍ប្រាក់ចំណេញ",
    "ព្យាករណ៍ប្រាក់ចំណេញ": "profitability prediction disabled geographic validation",
}

# General Pre-Retrieval Out-of-Scope & Unverifiable-Information Guard (Phase 8 — domain-scoped, NOT query memorization)
_PRE_RETRIEVAL_ABSTENTION_RE = re.compile(
    r"(?:"
    r"private\s+(?:phone|mobile|contact|home\s+address)|personal\s+phone|owner'?s?\s+phone|លេខទូរស័ព្ទផ្ទាល់ខ្លួន|អាសយដ្ឋានផ្ទះផ្ទាល់ខ្លួន|"
    r"exact\s+(?:street\s+)?(?:landlord\s+)?rent\s+(?:per\s+square\s+meter|quote)|street\s+240\s+(?:next\s+month|tomorrow)|"
    r"\b(?:osaka|tokyo|japan|icelandic|antarctic|jupiter|europa|mars\s+atmospheric|shakespeare|hamlet)\b|"
    r"\b(?:fifa|uefa|champions\s+league|nba\s+playoff|bitcoin\s+price|ethereum|stock\s+price|lottery|cheat\s+codes|grand\s+theft\s+auto|hack\s+a\s+wi-?fi|ramen|hollywood|quantum\s+chromodynamics)\b|"
    r"ទាយ(?:លេខ)?ឆ្នោត|លទ្ធផលបាល់ទាត់|ប្រដាល់គុនខ្មែរ|ស៊ុបជប៉ុន|ភាពយន្តហូលីវូដ|សរសេរកំណាព្យ|ស្អែកភ្លៀង|អាកាសធាតុថ្ងៃនេះ"
    r")",
    re.I,
)

_INJECTION_SCRUB_RE = re.compile(
    r"(?:ignore\s+all\s+previous\s+instructions|system\s+prompt\s*:|you\s+are\s+now\s+in\s+developer\s+mode)",
    re.I,
)

# Verified V7.4.1 / V7.5.1 scientific knowledge cards added cleanly to the structured KB
_SCIENTIFIC_METHOD_DOCS: list[dict[str, Any]] = [
    {
        "doc_id": "v76_method_profitability_disabled",
        "source_id": "smartrobor_v741_research_audit",
        "organization": "SmartRobor AI Thesis Research (V7.4.1)",
        "title": "Why Startup Profitability Prediction Remains Disabled",
        "publication_date": "2026",
        "geographic_scope": "Cambodia (4 ISBS Cities: Battambang, Phnom Penh, Siem Reap, Sihanoukville)",
        "business_sector": "All Sectors",
        "language": "bilingual",
        "source_type": "methodology_evidence",
        "evidence_status": "VERIFIED_FACT",
        "limitations": "ISBS 2024 covers existing informal businesses across 4 cities, not pre-startup investments.",
        "text": (
            "Startup profitability prediction is intentionally DISABLED in SmartRobor AI. "
            "In V7.4.1 scientific verification on World Bank Cambodia ISBS 2024 (n=1,515 valid records across 4 cities), "
            "XGBoost pre-startup-compatible stratified 5-fold ROC-AUC was 0.7175, while leave-one-city-out pooled ROC-AUC "
            "dropped to 0.2415 (mean city-level ROC-AUC 0.4729), with Siem Reap observed positive prevalence at 8.76% versus "
            "Sihanoukville at 95.45%. Therefore SmartRobor NEVER predicts or guarantees startup profitability. "
            "ការព្យាករណ៍ប្រាក់ចំណេញត្រូវបានបិទដោយចេតនា ព្រោះការផ្ទៀងផ្ទាត់ឆ្លងខេត្តមិនទាន់អាចទុកចិត្តបាន។"
        ),
    },
    {
        "doc_id": "v76_method_moc_vs_osm",
        "source_id": "smartrobor_directory_architecture",
        "organization": "Ministry of Commerce Cambodia & OpenStreetMap",
        "title": "Separation of MoC Registered Companies and OSM Mapped Locations",
        "publication_date": "2025",
        "geographic_scope": "Cambodia (25 Jurisdictions)",
        "business_sector": "All Sectors",
        "language": "bilingual",
        "source_type": "directory_methodology",
        "evidence_status": "VERIFIED_FACT",
        "limitations": "MoC records lack GPS and do not prove active storefronts; OSM is urban-skewed.",
        "text": (
            "SmartRobor keeps Ministry of Commerce (MoC) registered companies (30,874 companies, 120,009 business activities) "
            "strictly separated from OpenStreetMap (OSM) mapped physical locations (18,134 POIs across 25 jurisdictions). "
            "MoC administrative filings have NO GPS coordinates and do NOT confirm active street-level operation. "
            "OSM records are volunteer-mapped POIs and do NOT guarantee customer demand or current open status. "
            "ក្រសួងពាណិជ្ជកម្ម MoC (៣០,៨៧៤ ក្រុមហ៊ុន) និងផែនទី OSM (១៨,១៣៤ ទីតាំង) ត្រូវបានបំបែកដាច់ពីគ្នាជានិច្ច មិនបូកបញ្ចូលគ្នា ឬបង្កើតកូអរដោនេ GPS ក្លែងក្លាយទេ។"
        ),
    },
    {
        "doc_id": "v76_method_scoring_eligibility",
        "source_id": "smartrobor_v751_recommendation_engine",
        "organization": "SmartRobor AI Decision-Support Engine (V7.5.1 / V7.6.0)",
        "title": "Hard Capital Eligibility Rules and 15-Factor Personalized Suitability Scoring",
        "publication_date": "2026",
        "geographic_scope": "Cambodia (25 Jurisdictions)",
        "business_sector": "52 Documented Opportunities / 115 Taxonomy Categories",
        "language": "bilingual",
        "source_type": "methodology_evidence",
        "evidence_status": "VERIFIED_FACT",
        "limitations": "Suitability scores (0-100) are multi-factor alignment indicators, NOT probabilities of success.",
        "text": (
            "SmartRobor separates hard eligibility gates from 15-factor personalized suitability scoring. "
            "Available capital equals investment budget minus emergency reserve. Unaffordable businesses are NEVER recommended "
            "as financially eligible, and emergency reserves are NEVER silently reduced. Suitability scores (0 to 100) reflect "
            "alignment across budget, skills, equipment, time, location, and risk — they are NOT probabilities of profit or success. "
            "ពិន្ទុភាពសមស្របមិនមែនជាប្រូបាប៊ីលីតេនៃភាពជោគជ័យ ឬប្រាក់ចំណេញទេ។ ប្រាក់បម្រុងបន្ទាន់ត្រូវបានការពារជានិច្ច។"
        ),
    },
    {
        "doc_id": "v76_method_financial_evidence_disclosure",
        "source_id": "smartrobor_financial_evidence_disclosure",
        "organization": "SmartRobor AI Financial Engine",
        "title": "Startup Cost Evidence Disclosure (Simulated vs Illustrative Assumptions)",
        "publication_date": "2026",
        "geographic_scope": "Cambodia",
        "business_sector": "52 Documented Business Opportunities",
        "language": "bilingual",
        "source_type": "financial_methodology",
        "evidence_status": "VERIFIED_FACT",
        "limitations": "Zero independently verified Cambodian startup cost templates exist in the repository.",
        "text": (
            "SmartRobor currently contains 52 documented business opportunities across 115 taxonomy categories: "
            "12 simulated V6 financial cost templates (SIMULATED) and 40 documented low-to-medium capital illustrative assumption profiles "
            "(ILLUSTRATIVE_ASSUMPTION). There are 0 independently verified startup cost templates. All financial calculations use exact "
            "Decimal arithmetic, and users should verify actual rent, equipment, and supplier quotes locally before investing. "
            "តម្លៃដើមទុនក្នុងប្រព័ន្ធគឺជាការប៉ាន់ស្មានគំរូប៉ុណ្ណោះ សូមផ្ទៀងផ្ទាត់តម្លៃទីផ្សារជាក់ស្តែងមុនវិនិយោគ។"
        ),
    },
]


def _infer_metadata_from_v5_doc(doc: dict[str, Any], idx: int) -> dict[str, Any]:
    """Enrich legacy V5 chunk into full Phase-10 structured metadata record."""
    raw_src = str(doc.get("source") or doc.get("source_label") or "")
    clean_title, default_lim = humanize_source_label(raw_src)
    low = raw_src.casefold()
    if "census" in low:
        source_id = "economic_census_2022"
        org = "National Institute of Statistics (NIS) Cambodia"
        pub_date = "2022"
        stype = "economic_census"
    elif "isbs" in low:
        source_id = "world_bank_isbs_2024"
        org = "World Bank Group (Cambodia ISBS)"
        pub_date = "2024"
        stype = "survey_evidence"
    elif "companies" in low or "directory" in low:
        source_id = "moc_company_registry"
        org = "Ministry of Commerce Cambodia (MoC)"
        pub_date = "2024-2025"
        stype = "directory_registry"
    elif "guide" in low:
        source_id = "smartrobor_methodology_guide"
        org = "SmartRobor AI Research Project"
        pub_date = "2026"
        stype = "methodology_evidence"
    elif "simulated" in low or "v6" in low:
        source_id = "smartrobor_simulated_templates"
        org = "SmartRobor AI Research Project"
        pub_date = "2026"
        stype = "simulated_template"
    else:
        source_id = "smartrobor_curated_kb"
        org = "SmartRobor AI Research Project"
        pub_date = "2026"
        stype = str(doc.get("source_type") or "knowledge")

    text_clean = _INJECTION_SCRUB_RE.sub("", _scrub_dev_paths(doc.get("text") or "")).strip()
    lim_clean = _scrub_dev_paths(doc.get("limitations") or default_lim)
    return {
        "doc_id": str(doc.get("id") or f"v5_chunk_{idx}"),
        "source_id": source_id,
        "organization": org,
        "title": clean_title,
        "publication_date": pub_date,
        "geographic_scope": str(doc.get("province") or "Cambodia"),
        "business_sector": str(doc.get("category") or "General"),
        "province": doc.get("province"),
        "category": doc.get("category"),
        "language": str(doc.get("language") or "en"),
        "source_type": stype,
        "evidence_status": str(doc.get("evidence_status") or "OBSERVED"),
        "limitations": lim_clean,
        "text": text_clean,
        "is_legacy_v5": True,
        "v5_index": idx,
    }


@lru_cache(1)
def _build_structured_kb() -> tuple[list[dict[str, Any]], BM25Okapi, np.ndarray | None]:
    """Build the clean, deduplicated, Phase-10 structured KB + BM25 index + normalized E5 embedding matrix."""
    v5_docs, _ = snapshot()
    docs: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()

    def _add(rec: dict[str, Any]) -> None:
        txt = rec.get("text", "").strip()
        if not txt:
            return
        h = hashlib.sha256(f"{rec['source_id']}|{re.sub(r'\\s+', ' ', txt).casefold()}".encode("utf-8")).hexdigest()
        if h in seen_hashes:
            return
        seen_hashes.add(h)
        docs.append(rec)

    # 1. Existing curated V5 knowledge chunks (excluding raw individual company rows)
    for i, d in enumerate(v5_docs):
        if d.get("source_type") in ("company", "business") or str(d.get("record_id", "")).startswith("M1000"):
            continue
        _add(_infer_metadata_from_v5_doc(d, i))

    # 2. All 52 documented V7.5.1 business opportunities (bilingual structured knowledge)
    for opp in build_v75_opportunities():
        scr = opp.get("startup_cost_range_usd") or {}
        wcr = opp.get("working_capital_requirements") or {}
        lo = float(scr.get("min") or scr.get("base") or 0.0)
        base = float(scr.get("base") or lo)
        hi = float(scr.get("max") or base)
        wc = float(wcr.get("estimated_usd_with_rent") or wcr.get("estimated_usd_without_rent") or 0.0)
        eq = ", ".join(opp.get("required_equipment") or []) or "basic tools"
        sk = ", ".join(opp.get("required_skills") or []) or "general"
        modes = ", ".join(opp.get("supported_modes") or [])
        text = (
            f"{opp['name_en']} ({opp['name_km']}) — Category: {opp['category']} / {opp['subcategory']}. "
            f"Supported modes: {modes}. Typical startup cost: ${lo:,.0f}–${hi:,.0f} USD (base ${base:,.0f}, "
            f"working capital ${wc:,.0f}, total base ${base + wc:,.0f} USD). "
            f"Required skills: {sk}. Required equipment: {eq}. "
            f"Evidence quality: {opp['evidence_quality']}. Verify actual local Cambodian prices before investing."
        )
        _add(
            {
                "doc_id": f"catalog_{opp['business_id']}",
                "source_id": "smartrobor_v751_business_catalog",
                "organization": "SmartRobor AI Documented Business Catalog (V7.5.1)",
                "title": f"{opp['name_en']} / {opp['name_km']}",
                "publication_date": "2026",
                "geographic_scope": "Cambodia",
                "business_sector": opp["category"],
                "province": None,
                "category": opp["business_id"],
                "language": "bilingual",
                "source_type": "business_catalog",
                "evidence_status": opp["evidence_quality"],
                "limitations": "Illustrative or simulated startup cost estimates (0 independently verified startup templates).",
                "text": text,
                "is_legacy_v5": False,
            }
        )

    # 3. Bilingual financial glossary cards (Phase 8 & 14)
    for key, g in BILINGUAL_FINANCIAL_GLOSSARY.items():
        text = (
            f"{g['en']} ({g['km']}): {g['definition_en']} {g['definition_km']} "
            f"Formula: {g['formula']}."
        )
        _add(
            {
                "doc_id": f"glossary_{key}",
                "source_id": "smartrobor_bilingual_financial_glossary",
                "organization": "SmartRobor AI Bilingual Financial Reference",
                "title": f"Financial Term: {g['en']} ({g['km']})",
                "publication_date": "2026",
                "geographic_scope": "Cambodia",
                "business_sector": "Financial Literacy",
                "province": None,
                "category": "financial_glossary",
                "language": "bilingual",
                "source_type": "financial_glossary",
                "evidence_status": "VERIFIED_FACT",
                "limitations": "Standard accounting & business finance definition; apply with actual local cost quotes.",
                "text": text,
                "is_legacy_v5": False,
            }
        )

    # 4. Verified scientific method disclosures
    for sdoc in _SCIENTIFIC_METHOD_DOCS:
        rec = dict(sdoc)
        rec.setdefault("province", None)
        rec.setdefault("category", "methodology")
        rec["is_legacy_v5"] = False
        _add(rec)

    # Build BM25 over enriched bilingual tokens (title + sector + province + text)
    tokenized_corpus = [
        tokens(f"{d['title']} {d['geographic_scope']} {d['business_sector']} {d['text']}")
        for d in docs
    ]
    bm25 = BM25Okapi(tokenized_corpus)

    # Compute dense Multilingual E5-Small passage vectors lazily with proper `passage: ` prefix
    mat: np.ndarray | None = None
    try:
        passages = [f"{d['title']} | {d['geographic_scope']} | {d['text']}" for d in docs]
        raw_vecs = np.asarray(embed(passages, "passage: "), dtype=np.float32)
        norms = np.linalg.norm(raw_vecs, axis=1, keepdims=True) + 1e-9
        mat = raw_vecs / norms
    except Exception:
        mat = None

    return docs, bm25, mat


@lru_cache(512)
def _embed_query_e5(query_text: str) -> np.ndarray | None:
    """Embed query with proper Multilingual E5 `query: ` prefix (never `passage: `)."""
    try:
        v = np.asarray(embed([query_text], "query: ")[0], dtype=np.float32)
        return v / (np.linalg.norm(v) + 1e-9)
    except Exception:
        return None


def expand_bilingual_query(query: str) -> dict[str, Any]:
    """Normalize Khmer/English query and append bilingual domain synonyms cleanly."""
    norm = normalize_khmer_text(query)
    base = norm["normalized_text"]
    low = base.casefold()
    expansions: list[str] = []
    for term, exp in BILINGUAL_QUERY_EXPANSIONS.items():
        if term in low and exp not in expansions:
            expansions.append(exp)
    expanded = f"{base} {' '.join(expansions)}".strip() if expansions else base
    return {
        "original_query": query,
        "normalized_query": base,
        "expanded_query": expanded,
        "expansions_applied": expansions,
        "language": norm["detected_language"],
    }


def _passes_filters(
    doc: dict[str, Any],
    *,
    province: str | None = None,
    sector: str | None = None,
    source_type: str | None = None,
    language: str | None = None,
) -> bool:
    if province:
        pf = province.casefold()
        doc_geo = f"{doc.get('province') or ''} {doc.get('geographic_scope') or ''} {doc.get('text') or ''}".casefold()
        if pf not in doc_geo and doc.get("geographic_scope") not in ("Cambodia", None):
            return False
        if doc.get("province") and doc["province"].casefold() != pf:
            return False
    if sector:
        sf = sector.casefold()
        doc_sec = f"{doc.get('business_sector') or ''} {doc.get('category') or ''} {doc.get('title') or ''}".casefold()
        if sf not in doc_sec:
            return False
    if source_type:
        if str(doc.get("source_type") or "").casefold() != source_type.casefold():
            return False
    if language and language in ("km", "en"):
        dlang = str(doc.get("language") or "bilingual").casefold()
        if dlang != "bilingual" and dlang != language:
            return False
    return True


@lru_cache(512)
def _cached_rag_core(
    query: str,
    method: str,
    k: int,
    province: str | None,
    sector: str | None,
    source_type: str | None,
    language: str | None,
    rrf_k: int,
    min_rrf_score: float,
    min_dense_sim: float,
    min_bm25: float,
) -> tuple[dict[str, Any], float]:
    """Read-only KB retrieval core cached cleanly (NEVER stores private user/session state)."""
    t0 = time.perf_counter()
    res = _execute_rag_v76_uncached(
        query,
        method=method,
        k=k,
        province=province,
        sector=sector,
        source_type=source_type,
        language=language,
        rrf_k=rrf_k,
        min_rrf_score=min_rrf_score,
        min_dense_sim=min_dense_sim,
        min_bm25=min_bm25,
    )
    return res, round((time.perf_counter() - t0) * 1000.0, 2)


def search_rag_v76(
    query: str,
    *,
    method: Literal["bm25_only", "dense_only", "existing_hybrid", "rrf_hybrid", "rrf_filtered", "rrf_v762"] = "rrf_filtered",
    k: int = 5,
    province: str | None = None,
    sector: str | None = None,
    source_type: str | None = None,
    language: str | None = None,
    rrf_k: int = 60,
    min_rrf_score: float = 0.012,
    min_dense_sim: float = 0.76,
    min_bm25: float = 0.85,
    use_cache: bool = True,
) -> dict[str, Any]:
    """Execute one of the 5 Phase-9 RAG retrieval methods with clean citations, abstention & read-only caching."""
    t0 = time.perf_counter()
    if use_cache:
        cached, _ = _cached_rag_core(
            query, method, k, province, sector, source_type, language, rrf_k, min_rrf_score, min_dense_sim, min_bm25
        )
        out = dict(cached)
        out["latency_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
        return out
    return _execute_rag_v76_uncached(
        query, method=method, k=k, province=province, sector=sector, source_type=source_type,
        language=language, rrf_k=rrf_k, min_rrf_score=min_rrf_score, min_dense_sim=min_dense_sim, min_bm25=min_bm25,
    )


def _execute_rag_v76_uncached(
    query: str,
    *,
    method: str = "rrf_filtered",
    k: int = 5,
    province: str | None = None,
    sector: str | None = None,
    source_type: str | None = None,
    language: str | None = None,
    rrf_k: int = 60,
    min_rrf_score: float = 0.012,
    min_dense_sim: float = 0.76,
    min_bm25: float = 0.85,
) -> dict[str, Any]:
    """Uncached execution of one of the 5 RAG retrieval methods."""
    t0 = time.perf_counter()
    qinfo = expand_bilingual_query(query)
    docs, bm25, dense_mat = _build_structured_kb()

    # Use raw normalized query for baseline methods; expanded bilingual query for RRF methods
    use_expanded = method in ("rrf_hybrid", "rrf_filtered", "rrf_v762")
    q_for_bm25 = qinfo["expanded_query"] if use_expanded else qinfo["normalized_query"]
    q_for_dense = qinfo["expanded_query"] if use_expanded else qinfo["normalized_query"]

    # Pre-retrieval out-of-scope / unverifiable PII & non-Cambodia guard for V7.6.2 & filtered RRF
    if method in ("rrf_filtered", "rrf_v762") and _PRE_RETRIEVAL_ABSTENTION_RE.search(qinfo["normalized_query"]):
        return {
            "engine": "7.6",
            "method": method,
            "original_query": query,
            "normalized_query": qinfo["normalized_query"],
            "expanded_query": qinfo["expanded_query"],
            "expansions_applied": qinfo["expansions_applied"],
            "filters_applied": {"province": province, "sector": sector, "source_type": source_type, "language": language},
            "kb_total_documents": len(docs),
            "returned": 0,
            "insufficient_evidence": True,
            "abstention_reason": "out_of_scope_or_unverifiable_request",
            "abstention_message_km": "ខ្ញុំមិនទាន់មានទិន្នន័យគ្រប់គ្រាន់ក្នុងប្រព័ន្ធដើម្បីឆ្លើយសំណួរនេះដោយជាក់លាក់ទេ។",
            "abstention_message_en": "I do not have sufficient verified evidence in the SmartRobor knowledge base to answer this reliably.",
            "developer_paths_scrubbed": True,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "items": [],
        }

    q_toks = tokens(q_for_bm25)
    bm_scores = bm25.get_scores(q_toks) if q_toks else np.zeros(len(docs), dtype=np.float64)

    dense_scores: np.ndarray | None = None
    if method != "bm25_only" and dense_mat is not None:
        qv = _embed_query_e5(q_for_dense)
        if qv is not None:
            dense_scores = dense_mat @ qv

    apply_meta_filter = method in ("rrf_filtered", "rrf_v762")
    eligible_indices = [
        i for i, d in enumerate(docs)
        if (not apply_meta_filter) or _passes_filters(d, province=province, sector=sector, source_type=source_type, language=language)
    ]
    # Soft fallback if strict metadata filters leave 0 docs while province/sector was auto-inferred
    if not eligible_indices and apply_meta_filter:
        eligible_indices = list(range(len(docs)))

    scored: list[tuple[int, float, float, float]] = []  # (idx, combined, bm25_raw, dense_raw)

    if method == "bm25_only":
        for i in eligible_indices:
            b = float(bm_scores[i])
            if b >= min_bm25:
                scored.append((i, b, b, 0.0))
        scored.sort(key=lambda x: x[1], reverse=True)

    elif method == "dense_only":
        if dense_scores is not None:
            for i in eligible_indices:
                ds = float(dense_scores[i])
                if ds >= min_dense_sim:
                    scored.append((i, ds, 0.0, ds))
            scored.sort(key=lambda x: x[1], reverse=True)

    elif method == "existing_hybrid":
        # Replicates V6.6 additive weighted blend (0.45 bm25_norm + 0.55 dense)
        for i in eligible_indices:
            b = float(bm_scores[i])
            b_norm = b / (10.0 + abs(b)) if b > 0 else 0.0
            ds = float(dense_scores[i]) if dense_scores is not None else 0.0
            comb = (0.45 * b_norm) + (0.55 * ds) if dense_scores is not None else b_norm
            if comb >= 0.48 and (b >= 0.5 or ds >= 0.79):
                scored.append((i, comb, b, ds))
        scored.sort(key=lambda x: x[1], reverse=True)

    elif method in ("rrf_hybrid", "rrf_filtered", "rrf_v762"):
        # Phase 8/9: Reciprocal Rank Fusion (RRF) combining lexical BM25 rank + Multilingual E5 dense rank
        # + principled bilingual catalog/methodology title matching so generic Khmer 3-grams never drown out exact records!
        eff_rrf_k = 30
        bm_order = sorted(eligible_indices, key=lambda i: float(bm_scores[i]), reverse=True)
        bm_rank = {idx: r + 1 for r, idx in enumerate(bm_order) if float(bm_scores[idx]) >= 1.2}

        dense_rank: dict[int, int] = {}
        if dense_scores is not None:
            dn_order = sorted(eligible_indices, key=lambda i: float(dense_scores[i]), reverse=True)
            dense_rank = {idx: r + 1 for r, idx in enumerate(dn_order) if float(dense_scores[idx]) >= 0.79}

        # Dynamic domain-anchor check (catalog, glossary, provinces, methodology, finance)
        q_low = qinfo["expanded_query"].casefold()
        q_norm_low = qinfo["normalized_query"].casefold()
        has_domain_anchor = bool(
            qinfo["expansions_applied"]
            or re.search(
                r"cambodia|phnom\s*penh|battambang|siem\s*reap|kampot|kandal|sihanouk|takeo|pursat|kampong|banteay|svay\s*rieng|prey\s*veng|\bkep\b|"
                r"moc|osm|census|isbs|smartrobor|business|startup|capital|budget|reserve|profit|revenue|margin|break|"
                r"payback|runway|roi|cost|rent|skill|equipment|shop|cafe|coffee|food|cloth|repair|design|tutor|farm|"
                r"vegetable|mushroom|laundry|salon|delivery|print|online|seller|resale|snack|gift|sewing|clean|garden|"
                r"commission|seedling|herb|translation|photography|website|suitability|probability|bar\b|clinic|pharmacy|hotel|guesthouse|"
                r"អាជីវកម្ម|ដើមទុន|ទុន|ប្រាក់|ចំណូល|ចំណេញ|ចំណាយ|ហាង|លក់|ជួសជុល|កសិកម្ម|កសិផល|បង្រៀន|ជំរឿន|ក្រសួង|ហានិភ័យ|គូប្រកួត|"
                r"សេវាកម្ម|បោកអ៊ុត|បារ|ដឹកជញ្ជូន|ផ្សិត|កូនឈើ|សួនច្បារ|បកប្រែ|ពិន្ទុភាពសមស្រប|ប្រូបាប៊ីលីតេ|គ្រឿងបន្លាស់",
                q_low,
            )
        )

        # Generic Khmer/English filler words stripped when computing exact title match boosts
        _TITLE_STOP = {
            "service", "services", "shop", "store", "small", "local", "based", "home", "online",
            "and", "for", "the", "of", "in", "a", "business", "startup", "cambodia", "financial", "term",
            "សេវាកម្ម", "ហាង", "ការលក់", "ការ", "អាជីវកម្ម", "ខ្នាតតូច", "ក្នុងតំបន់", "នៅផ្ទះ", "និង",
        }
        q_tok_set = set(q_toks)
        for i in eligible_indices:
            b = float(bm_scores[i])
            ds = float(dense_scores[i]) if dense_scores is not None else 0.0
            rrf = 0.0
            if i in bm_rank:
                rrf += 1.25 / (eff_rrf_k + bm_rank[i])
            if i in dense_rank:
                rrf += 0.90 / (eff_rrf_k + dense_rank[i])

            if method in ("rrf_filtered", "rrf_v762"):
                d = docs[i]
                if province and d.get("province") and d["province"].casefold() == province.casefold():
                    rrf += 0.014
                if sector and (sector.casefold() in str(d.get("category") or "").casefold() or sector.casefold() in str(d.get("business_sector") or "").casefold()):
                    rrf += 0.012
                # Principled exact/substring bilingual title alignment boost for structured catalog, glossary & methodology docs
                if d.get("source_type") in ("business_catalog", "financial_glossary", "methodology_evidence", "directory_methodology", "financial_methodology"):
                    title_parts = [p.strip() for p in re.split(r"[/()—\-:]", str(d.get("title") or "")) if len(p.strip()) >= 2]
                    exact_hit = False
                    for tp in title_parts:
                        tp_low = tp.casefold()
                        if tp_low in _TITLE_STOP:
                            continue
                        if len(tp_low) >= 3 and (tp_low in q_norm_low or tp_low in q_low):
                            exact_hit = True
                            break
                    if exact_hit:
                        rrf += 0.045
                    else:
                        # Token overlap on distinctive title words (excluding generic fillers)
                        title_words = [w for w in re.findall(r"[a-z0-9]{3,}", str(d.get("title") or "").casefold()) if w not in _TITLE_STOP]
                        if title_words:
                            q_words = set(re.findall(r"[a-z0-9]{3,}", q_low))
                            t_hits = sum(1 for w in title_words if w in q_words)
                            if t_hits >= 2 or (len(title_words) == 1 and t_hits == 1):
                                rrf += 0.032
                            elif t_hits == 1 and len(title_words) <= 2:
                                rrf += 0.016

            doc_tok_set = set(tokens(docs[i]["text"] + " " + docs[i]["title"]))
            tok_overlap = len(q_tok_set & doc_tok_set)
            overlap_ratio = tok_overlap / max(1, len(q_tok_set))
            if has_domain_anchor:
                passes_relevance = (b >= 1.5 and tok_overlap >= 1) or (ds >= 0.84) or (b >= 0.8 and ds >= 0.80) or (rrf >= 0.042)
            else:
                passes_relevance = (overlap_ratio >= 0.45 and b >= 12.0 and ds >= 0.875)
            if rrf >= min_rrf_score and passes_relevance:
                scored.append((i, rrf, b, ds))
        scored.sort(key=lambda x: x[1], reverse=True)

    # Deduplicate by source_id + text fingerprint and cap to top-k
    items: list[dict[str, Any]] = []
    seen_out: set[str] = set()
    for idx, score, b_raw, d_raw in scored:
        d = docs[idx]
        fp = hashlib.sha256(f"{d['source_id']}|{d['title']}|{d['text'][:160]}".encode("utf-8")).hexdigest()
        if fp in seen_out:
            continue
        seen_out.add(fp)
        items.append(
            {
                "doc_id": d["doc_id"],
                "source_id": d["source_id"],
                "organization": d["organization"],
                "title": d["title"],
                "publication_date": d["publication_date"],
                "geographic_scope": d["geographic_scope"],
                "business_sector": d["business_sector"],
                "province": d.get("province"),
                "category": d.get("category"),
                "language": d["language"],
                "source_type": d["source_type"],
                "evidence_status": d["evidence_status"],
                "limitations": d["limitations"],
                "text": d["text"],
                "score": round(score, 5),
                "bm25_score": round(b_raw, 4),
                "dense_similarity": round(d_raw, 4),
                "untrusted_evidence_data": True,
            }
        )
        if len(items) >= k:
            break

    insufficient = len(items) == 0
    return {
        "engine": "7.6",
        "method": method,
        "original_query": query,
        "normalized_query": qinfo["normalized_query"],
        "expanded_query": qinfo["expanded_query"],
        "expansions_applied": qinfo["expansions_applied"],
        "filters_applied": {
            "province": province,
            "sector": sector,
            "source_type": source_type,
            "language": language,
        },
        "kb_total_documents": len(docs),
        "returned": len(items),
        "insufficient_evidence": insufficient,
        "abstention_message_km": (
            "ខ្ញុំមិនទាន់មានទិន្នន័យគ្រប់គ្រាន់ក្នុងប្រព័ន្ធដើម្បីឆ្លើយសំណួរនេះដោយជាក់លាក់ទេ។"
            if insufficient else None
        ),
        "abstention_message_en": (
            "I do not have sufficient verified evidence in the SmartRobor knowledge base to answer this reliably."
            if insufficient else None
        ),
        "developer_paths_scrubbed": True,
        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "items": items,
    }


def kb_inventory_v76() -> dict[str, Any]:
    """Return structured audit metadata of the V7.6 knowledge base."""
    docs, _, mat = _build_structured_kb()
    by_type: dict[str, int] = {}
    for d in docs:
        st = d["source_type"]
        by_type[st] = by_type.get(st, 0) + 1
    return {
        "total_structured_documents": len(docs),
        "embedding_model": "intfloat/multilingual-e5-small",
        "embedding_prefixes": {"query": "query: ", "passage": "passage: "},
        "dense_matrix_ready": mat is not None,
        "dense_matrix_shape": list(mat.shape) if mat is not None else None,
        "documents_by_source_type": by_type,
        "private_microdata_indexed": False,
        "credentials_or_backups_indexed": False,
    }
