"""Phase 4: Hybrid 36-Intent & Multi-Intent Router (Deterministic Linguistic Rules + Multilingual E5 Semantic Fallback).

Supports all 36 exact Phase-4 intents and extracts multiple simultaneous intents in a single utterance
(e.g., budget + location + coffee interest + risk assessment) without dropping secondary questions.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

import numpy as np

from src.v7_6.entity_extractor import extract_entities_v76
from src.v7_6.khmer_nlp import normalize_khmer_text

ALL_36_INTENTS: tuple[str, ...] = (
    "GREETING",
    "BUSINESS_RECOMMENDATION",
    "PROFILE_UPDATE",
    "BUDGET_UPDATE",
    "RESERVE_UPDATE",
    "LOCATION_UPDATE",
    "SKILL_UPDATE",
    "BUSINESS_INTEREST",
    "BUSINESS_EXCLUSION",
    "BUSINESS_COMPARISON",
    "BUSINESS_DETAILS",
    "MARKET_ANALYSIS",
    "COMPETITOR_SEARCH",
    "SUPPLIER_SEARCH",
    "MOC_DIRECTORY_SEARCH",
    "LOCATION_ANALYSIS",
    "FINANCIAL_CALCULATION",
    "FINANCIAL_WHAT_IF",
    "BREAK_EVEN",
    "PAYBACK_PERIOD",
    "CASH_FLOW",
    "ROI_EXPLANATION",
    "RISK_ASSESSMENT",
    "BUSINESS_PLAN",
    "SWOT_ANALYSIS",
    "BUSINESS_MODEL_CANVAS",
    "ACTION_PLAN",
    "EXPLAIN_RECOMMENDATION",
    "ALTERNATIVE_BUSINESS",
    "KNOWLEDGE_QUESTION",
    "CONTEXTUAL_FOLLOW_UP",
    "CORRECTION",
    "RESET_CONTEXT",
    "HELP",
    "OUT_OF_SCOPE",
    "UNKNOWN",
)

# High-precision linguistic rules for all 36 intents
_INTENT_RULES: list[tuple[str, float, re.Pattern[str]]] = [
    ("RESET_CONTEXT", 0.98, re.compile(r"សន្ទនាថ្មី|ចាប់ផ្តើមថ្មី|សម្អាត(?:ប្រវត្តិ|ការសន្ទនា)|លុបព័ត៌មាន|new\s+conversation|start\s+over|reset\s+(?:conversation|context|chat|memory)|clear\s+history", re.I)),
    ("CORRECTION", 0.94, re.compile(r"សរសេរខុស|វាយច្រឡំ|តាមពិត|កែប្រែ|កែសម្រួល|កែដើមទុន|កែប្រាក់បម្រុង|ប្តូរដើមទុន|មិនមែន.{1,30}ទេ|actually|i\s+meant|wrong\s+budget|correction|made\s+a\s+mistake|my\s+mistake|changed\s+my\s+mind|update\s+my\s+|change\s+my\s+|remove\s+.*from\s+(?:my\s+)?excluded", re.I)),
    ("GREETING", 0.95, re.compile(r"^(?:សួស្តី|សួស្ដី|ជម្រាបសួរ|អរុណសួស្តី|hello|hi|hey|good\s+(?:morning|afternoon|evening))[\s!.,។]*$", re.I)),
    ("HELP", 0.94, re.compile(r"^(?:ជួយផង|ជួយប្រាប់របៀបប្រើ|តើអ្នកអាចជួយ(?:អ្វី|អី)បាន(?:ខ្លះ)?|អ្នកធ្វើ(?:អ្វី|អី)បានខ្លះ|help|what\s+can\s+you\s+do|how\s+to\s+use)[\s?!.,។]*$", re.I)),
    ("OUT_OF_SCOPE", 0.93, re.compile(r"អាកាសធាតុ|លទ្ធផលបាល់ទាត់|ទាយឆ្នោត|ធានាប្រាក់ចំណេញ\s*100|រកបានប៉ុន្មានក្នុងមួយខែ\?$|weather\s+today|football\s+score|lottery|write\s+a\s+poem|politics|bitcoin\s+price\s+prediction|guarantee\s+100%\s+profit|exact\s+monthly\s+profit\s+of|pedestrian\s+foot\s+traffic|landlord\s+phone\s+number|exact\s+verified\s+electricity\s+bill", re.I)),
    ("BUSINESS_COMPARISON", 0.95, re.compile(r"ប្រៀបធៀប|មួយណាល្អជាង|មួយណាចំណាយតិចជាង|compare|versus|\bvs\.?\b|which\s+is\s+better|cheaper\s+option", re.I)),
    ("RISK_ASSESSMENT", 0.94, re.compile(r"ហានិភ័យ|គ្រោះថ្នាក់|បញ្ហាប្រឈម|ប្រថុយ|risk(?:s|\s+assessment)?|lower\s+risk|safer|danger|what\s+could\s+go\s+wrong", re.I)),
    ("SWOT_ANALYSIS", 0.95, re.compile(r"\bswot\b|ចំណុចខ្លាំង.*ចំណុចខ្សោយ|strengths?\s+and\s+weaknesses?", re.I)),
    ("BUSINESS_MODEL_CANVAS", 0.95, re.compile(r"\bbmc\b|business\s+model\s+canvas|ផ្ទាំងគំរូអាជីវកម្ម", re.I)),
    ("ACTION_PLAN", 0.94, re.compile(r"ផែនការ\s*30\s*ថ្ងៃ|30[\s-]*day|action\s+plan|roadmap|ជំហានដំបូង|សប្តាហ៍ទី១", re.I)),
    ("BUSINESS_PLAN", 0.94, re.compile(r"ផែនការអាជីវកម្ម|បង្កើតផែនការ|ធ្វើផែនការ|business\s+plan|create\s+a?\s*plan", re.I)),
    ("MOC_DIRECTORY_SEARCH", 0.95, re.compile(r"\bmoc\b|ក្រសួងពាណិជ្ជកម្ម|ក្រុមហ៊ុនចុះបញ្ជី|បញ្ជីក្រុមហ៊ុន|registered\s+(?:companies|businesses)|company\s+directory|registration\s+(?:id|number)", re.I)),
    ("SUPPLIER_SEARCH", 0.93, re.compile(r"អ្នកផ្គត់ផ្គង់|កន្លែងទិញដុំ|បោះដុំ|supplier(?:s)?|wholesaler(?:s)?|where\s+to\s+buy\s+stock", re.I)),
    ("COMPETITOR_SEARCH", 0.93, re.compile(r"គូប្រកួត|ដៃគូប្រកួត|មានហាងប៉ុន្មាន|competitor(?:s)?|nearby\s+(?:shops|cafes|businesses)|how\s+many\s+.*nearby", re.I)),
    ("LOCATION_ANALYSIS", 0.90, re.compile(r"វិភាគទីតាំង|ទីតាំងណាល្អ|កាំ\s*\d|location\s+analysis|where\s+should\s+i\s+(?:open|start)|good\s+location|radius", re.I)),
    ("MARKET_ANALYSIS", 0.90, re.compile(r"វិភាគទីផ្សារ|ស្ថានភាពទីផ្សារ|ជំរឿនសេដ្ឋកិច្ច|market\s+analysis|economic\s+census|market\s+condition", re.I)),
    ("BREAK_EVEN", 0.95, re.compile(r"ចំណុចរួច(?:ថ្លៃ)?ដើម|រួចថ្លៃដើម|លក់ប៉ុន្មាន.*រួចដើម|break[\s-]*even|how\s+many\s+(?:units|cups).*break\s+even", re.I)),
    ("PAYBACK_PERIOD", 0.95, re.compile(r"រយៈពេលរួចដើម|រួចដើម(?:ក្នុង)?រយៈពេល|ប៉ុន្មានខែ.*រួចដើម|payback(?:\s+period)?|recover\s+(?:my\s+)?investment|how\s+long.*break\s+even", re.I)),
    ("CASH_FLOW", 0.94, re.compile(r"លំហូរសាច់ប្រាក់|ទ្រាំទ្រ.*គ្មានចំណូល|cash\s*flow|cash\s*runway|operate\s+without\s+revenue", re.I)),
    ("ROI_EXPLANATION", 0.94, re.compile(r"\broi\b|return\s+on\s+investment|អត្រាផលចំណេញ", re.I)),
    ("FINANCIAL_WHAT_IF", 0.93, re.compile(r"(?:បើ|what\s+(?:if|happens)).*(?:ថ្លៃជួល|ការលក់|បុគ្គលិក|ផ្សព្វផ្សាយ|ចំណាយ.*ខែ|នៅផ្ទះ|ពីផ្ទះ|ឧបករណ៍|rent|sales|hire|marketing|from\s+home|own\s+equipment|reduce\s+capital)", re.I)),
    ("FINANCIAL_CALCULATION", 0.92, re.compile(r"(?:មួយ|1)\s*ខែ(?:រក)?បានប៉ុន្មាន|ចំណូល(?:លក់|សរុប)?(?:ប្រចាំខែ)?ប៉ុន្មាន|ដើមទុនប្រើប្រាស់ប៉ុន្មាន|នៅសល់ដើមទុនប៉ុន្មាន|គណនា(?:ចំណូល|ចំណេញ|ប្រាក់ចំណេញ|ដើមទុន|ហិរញ្ញវត្ថុ)|calculate\s+(?:revenue|profit|cost|budget)|how\s+much\s+(?:revenue|capital|money)\s+(?:per\s+month|needed|to\s+start|do\s+i\s+have\s+available|remaining)|what\s+is\s+(?:my\s+|gross\s+)?monthly\s+(?:revenue|sales)|monthly\s+revenue\s+ប៉ុន្មាន", re.I)),
    ("EXPLAIN_RECOMMENDATION", 0.94, re.compile(r"^(?:ហេតុអ្វី|ម៉េចបាន|why)[\s?!។]*$|ហេតុអ្វី(?:បានជា)?.*(?:ណែនាំ|ចំណាត់ថ្នាក់)|why\s+did\s+you\s+recommend|explain\s+(?:your\s+)?recommendation", re.I)),
    ("ALTERNATIVE_BUSINESS", 0.93, re.compile(r"មាន(?:អ្វី|អី|មុខរបរ)ផ្សេងទៀត(?:ទេ|អត់)?|ហើយមួយទៀត|ជម្រើសផ្សេង|other\s+options?|any\s+other\s+business|alternatives?|what\s+else", re.I)),
    ("BUSINESS_DETAILS", 0.92, re.compile(r"ចង់ដឹងលម្អិត|ព័ត៌មានលម្អិត|យកមួយទី\s*\d|tell\s+me\s+more|more\s+details?|select\s+(?:number|option)\s*\d|pick\s+#?\d", re.I)),
    ("KNOWLEDGE_QUESTION", 0.90, re.compile(r"មានន័យដូចម្តេច|ជាអ្វី|ខុសគ្នាដូចម្តេច|ខុសគ្នាយ៉ាងណា|លើកលែងពន្ធ.*តាមច្បាប់|ទាយប្រូបាប៊ីលីតេចំណេញ|what\s+is\s+(?:working\s+capital|gross\s+profit|margin|fixed\s+cost|variable\s+cost|depreciation)|difference\s+between|explain\s+(?:the\s+concept|what)", re.I)),
    ("BUSINESS_RECOMMENDATION", 0.90, re.compile(r"គួររកស៊ី(?:អ្វី|អី)|អាចរកស៊ី(?:អ្វី|អី)|រកស៊ី(?:អ្វី|អី)(?:ល្អ|បាន)|មានមុខរបរ(?:អ្វី|អី)(?:ខ្លះ)?|ណែនាំអាជីវកម្ម|បើកអាជីវកម្ម(?:អ្វី|អី)|មិនដឹងថារកស៊ី(?:អ្វី|អី)|recommend|what\s+(?:small\s+)?business(?:es)?\s+(?:should|can|are)|what\s+should\s+i\s+(?:open|start)|can\s+i\s+start\s+something|business\s+ideas?|suggest\s+.*business|should\s+i\s+start", re.I)),
    ("CONTEXTUAL_FOLLOW_UP", 0.88, re.compile(r"^(?:ចុះបើ|បើនៅ|បើខ្ញុំ|ហើយចុះ|ត្រឡប់ទៅ|what\s+about|and\s+in\s+|how\s+about|return\s+to)\b", re.I)),
]

# Multilingual E5 semantic prototypes for fallback classification when no hard linguistic rule fires strongly
_SEMANTIC_EXEMPLARS: dict[str, str] = {
    "BUSINESS_RECOMMENDATION": "What small business should I start with my budget in Cambodia? តើខ្ញុំគួររកស៊ីអ្វីល្អតាមដើមទុន?",
    "BUSINESS_COMPARISON": "Compare two or three business ideas side by side. ប្រៀបធៀបអាជីវកម្មពីរ ឬបីជម្រើស",
    "RISK_ASSESSMENT": "What are the financial and operational risks of this business? តើអាជីវកម្មនេះមានហានិភ័យអ្វីខ្លះ?",
    "FINANCIAL_CALCULATION": "Calculate monthly sales revenue, fixed expenses, and startup costs. គណនាចំណូល ចំណាយ និងដើមទុនចាប់ផ្តើម",
    "MOC_DIRECTORY_SEARCH": "Search registered companies in Cambodia Ministry of Commerce registry. ស្វែងរកក្រុមហ៊ុនចុះបញ្ជីក្រសួងពាណិជ្ជកម្ម",
    "COMPETITOR_SEARCH": "Find nearby competitors and mapped businesses in my province. ស្វែងរកគូប្រកួតនៅក្បែរទីតាំង",
    "BUSINESS_PLAN": "Create a business plan and 30-day preparation steps. បង្កើតផែនការអាជីវកម្ម និងជំហានត្រៀម",
    "KNOWLEDGE_QUESTION": "Explain business finance terminology such as working capital or gross margin. ពន្យល់ពាក្យហិរញ្ញវត្ថុអាជីវកម្ម",
    "SUPPLIER_SEARCH": "Find wholesale suppliers and vendors in Cambodia. ស្វែងរកអ្នកផ្គត់ផ្គង់ទំនិញដុំ",
    "ALTERNATIVE_BUSINESS": "Show other different business ideas. បង្ហាញជម្រើសអាជីវកម្មផ្សេងទៀត",
}


@lru_cache(1)
def _get_exemplar_embeddings() -> tuple[list[str], np.ndarray] | None:
    """Lazily compute normalized Multilingual E5-Small embeddings for semantic intent fallback."""
    try:
        from src.v5.knowledge import embed
        labels = list(_SEMANTIC_EXEMPLARS.keys())
        passages = [_SEMANTIC_EXEMPLARS[k] for k in labels]
        vecs = np.asarray(embed(passages, "passage: "), dtype=np.float32)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-9
        return labels, vecs / norms
    except Exception:
        return None


def _semantic_intent_fallback(query_text: str) -> tuple[str, float]:
    """Use existing Multilingual E5-Small embeddings (with `query:` prefix) for semantic intent matching."""
    packed = _get_exemplar_embeddings()
    if packed is None:
        return "UNKNOWN", 0.0
    try:
        from src.v5.knowledge import embed
        labels, mat = packed
        qv = np.asarray(embed([query_text], "query: ")[0], dtype=np.float32)
        qv = qv / (np.linalg.norm(qv) + 1e-9)
        sims = mat @ qv
        best_i = int(np.argmax(sims))
        return labels[best_i], round(float(sims[best_i]), 4)
    except Exception:
        return "UNKNOWN", 0.0


def classify_intents_v76(
    message: str,
    *,
    has_prior_recs: bool = False,
    use_semantic_fallback: bool = False,
) -> dict[str, Any]:
    """Hybrid 36-intent + multi-intent classifier combining linguistic rules, entities, context & optional E5 embeddings."""
    norm = normalize_khmer_text(message)
    ext = extract_entities_v76(message, normalized_info=norm)
    s = norm["normalized_text"]
    slots = ext["slots"]

    matched: list[tuple[str, float, str]] = []
    for intent_name, conf, pat in _INTENT_RULES:
        if pat.search(s):
            matched.append((intent_name, conf, "linguistic_rule"))

    # Add entity-driven secondary/primary intents
    if (slots["is_correction"] or slots.get("reconsider_categories")) and not any(x[0] == "CORRECTION" for x in matched):
        matched.append(("CORRECTION", 0.93, "entity_rule"))
    if slots["emergency_reserve"] is not None or slots.get("emergency_reserve_pct") is not None:
        matched.append(("RESERVE_UPDATE", 0.91, "entity_rule"))
    if slots["investment_budget"] is not None:
        matched.append(("BUDGET_UPDATE", 0.90, "entity_rule"))
    if slots["province"] is not None:
        matched.append(("LOCATION_UPDATE", 0.88, "entity_rule"))
    if slots["skills"] or slots["lacked_skills"]:
        matched.append(("SKILL_UPDATE", 0.88, "entity_rule"))
    if slots["excluded_categories"]:
        matched.append(("BUSINESS_EXCLUSION", 0.91, "entity_rule"))
    if slots["preferred_categories"]:
        matched.append(("BUSINESS_INTEREST", 0.87, "entity_rule"))
    if (
        slots["existing_equipment"]
        or slots["unavailable_equipment"]
        or slots.get("borrowed_equipment")
        or slots.get("planned_equipment_purchases")
        or slots["premises"]
        or slots["excluded_premises"]
        or slots["has_premises"] is not None
        or slots["no_debt_preference"]
        or slots["historical_experience"]
        or slots["available_hours_per_week"] is not None
        or slots["risk_tolerance"]
    ):
        matched.append(("PROFILE_UPDATE", 0.85, "entity_rule"))
    if (slots["selling_price"] is not None and slots["daily_sales_volume"] is not None) or slots["equipment_spending"] is not None:
        matched.append(("FINANCIAL_CALCULATION", 0.96, "entity_rule"))
    if slots["rent_increase_pct"] is not None or slots["sales_decrease_pct"] is not None or slots["extra_monthly_expense"] is not None:
        matched.append(("FINANCIAL_WHAT_IF", 0.96, "entity_rule"))
    if slots["is_return_to_confirmed"]:
        matched.append(("CONTEXTUAL_FOLLOW_UP", 0.95, "return_to_confirmed_rule"))

    # Context-aware promotion of short follow-ups ("បើនៅសៀមរាបវិញ?", "បើខ្ញុំមានតែ 500 ដុល្លារវិញ?", "ចុះបើធ្វើនៅផ្ទះវិញ?")
    if has_prior_recs and slots["is_hypothetical"] and not any(x[0] in ("FINANCIAL_WHAT_IF", "BUSINESS_COMPARISON", "RISK_ASSESSMENT", "RESERVE_UPDATE") for x in matched):
        matched.append(("CONTEXTUAL_FOLLOW_UP", 0.92, "context_rule"))

    # Deduplicate keeping highest confidence per intent
    best_by_intent: dict[str, tuple[float, str]] = {}
    for iname, conf, method in matched:
        if iname not in best_by_intent or conf > best_by_intent[iname][0]:
            best_by_intent[iname] = (conf, method)

    # Priority ordering so action/question intents take primary over bare slot updates
    priority = [
        "RESET_CONTEXT", "OUT_OF_SCOPE", "GREETING", "HELP",
        "CORRECTION", "SWOT_ANALYSIS", "BUSINESS_MODEL_CANVAS", "ACTION_PLAN", "BUSINESS_PLAN",
        "BUSINESS_COMPARISON", "RISK_ASSESSMENT", "MOC_DIRECTORY_SEARCH", "SUPPLIER_SEARCH",
        "COMPETITOR_SEARCH", "LOCATION_ANALYSIS", "MARKET_ANALYSIS",
        "BREAK_EVEN", "PAYBACK_PERIOD", "CASH_FLOW", "ROI_EXPLANATION",
        "FINANCIAL_WHAT_IF", "FINANCIAL_CALCULATION",
        "EXPLAIN_RECOMMENDATION", "ALTERNATIVE_BUSINESS", "BUSINESS_DETAILS",
        "KNOWLEDGE_QUESTION", "BUSINESS_RECOMMENDATION", "CONTEXTUAL_FOLLOW_UP",
        "RESERVE_UPDATE", "BUSINESS_EXCLUSION", "BUDGET_UPDATE", "LOCATION_UPDATE",
        "SKILL_UPDATE", "BUSINESS_INTEREST", "PROFILE_UPDATE",
    ]
    ordered_intents = [k for k in priority if k in best_by_intent]

    # When user provides budget + location + interest + asks a secondary analysis (e.g., risk), keep BOTH!
    primary = ordered_intents[0] if ordered_intents else "UNKNOWN"
    primary_conf = best_by_intent[primary][0] if ordered_intents else 0.0
    method_used = best_by_intent[primary][1] if ordered_intents else "none"

    # Special multi-intent nuance: "ខ្ញុំមាន 3000 USD នៅភ្នំពេញ ចង់លក់កាហ្វេ ហើយចង់ដឹងថាតើមានហានិភ័យអ្វីខ្លះ?"
    # `RISK_ASSESSMENT` is primary (explicit question asked!) while BUDGET_UPDATE, LOCATION_UPDATE, BUSINESS_INTEREST are secondary!
    # When user only gives budget + asks nothing else (e.g. "I have $3000 in Battambang"), primary is BUDGET_UPDATE (or BUSINESS_RECOMMENDATION if explicitly asked).

    if (primary == "UNKNOWN" or primary_conf < 0.72) and use_semantic_fallback:
        sem_intent, sem_sim = _semantic_intent_fallback(s)
        if sem_sim >= 0.78:
            primary = sem_intent
            primary_conf = sem_sim
            method_used = "multilingual_e5_semantic"
            if sem_intent not in ordered_intents:
                ordered_intents.insert(0, sem_intent)

    secondary = [i for i in ordered_intents if i != primary]
    clarification_needed = (primary == "UNKNOWN") or (primary_conf < 0.50)

    return {
        "primary_intent": primary,
        "confidence": round(primary_conf, 4),
        "classification_method": method_used,
        "secondary_intents": secondary,
        "all_intents": ordered_intents or ["UNKNOWN"],
        "is_multi_intent": len(ordered_intents) > 1,
        "clarification_needed": clarification_needed,
        "extraction": ext,
    }
