"""V6.6 Hierarchical MoC Business Activity Classification Pipeline & Reviewer Store.

Pipeline stages (preserving all original MoC records untouched):
  1. EXACT_CODE         — Verified official CSIC / ISIC Rev.4 3-digit or 5-digit code mapping
  2. RULE_BASED         — Normalized Khmer/English text & synonym matching on activity descriptions
  3. SEMANTIC_CANDIDATE — Fuzzy + Multilingual E5 semantic similarity (NOT auto-accepted)
  4. MANUAL_REVIEW      — Ambiguous/multi-variant or borderline candidates requiring human review
  5. UNCLASSIFIED       — No reliable mapping
  6. VERIFIED           — Researcher-approved or corrected override stored separately in SQLite
"""

from __future__ import annotations

import csv
import difflib
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd

from src.directory import ROOT, connect
from src.v6_5.data import DATA as V65_DATA
from src.v6_5.planning import taxonomy
from src.v6_5.survey import database, log

OUT_V66 = ROOT / "reports/v6_6"
DATA_V66 = ROOT / "datasets/processed/v6_6"

STATUS_ORDER = (
    "VERIFIED",
    "EXACT_CODE",
    "RULE_BASED",
    "SEMANTIC_CANDIDATE",
    "MANUAL_REVIEW",
    "UNCLASSIFIED",
)

# Official UN ISIC Rev.4 / NIS Cambodia CSIC 2-digit divisions -> broad sector label
ISIC_DIV2_SECTORS: dict[str, str] = {
    "01": "Agriculture",
    "02": "Agriculture",
    "03": "Agriculture",
    "05": "Mining & Quarrying",
    "06": "Mining & Quarrying",
    "07": "Mining & Quarrying",
    "08": "Mining & Quarrying",
    "09": "Mining & Quarrying",
    **{f"{d:02d}": "Manufacturing" for d in range(10, 34)},
    "35": "Utilities & Energy",
    "36": "Utilities & Energy",
    "37": "Utilities & Energy",
    "38": "Utilities & Energy",
    "39": "Utilities & Energy",
    "41": "Construction",
    "42": "Construction",
    "43": "Construction",
    "45": "Automotive & Repair",
    "46": "Wholesale",
    "47": "Retail",
    "49": "Transportation and logistics",
    "50": "Transportation and logistics",
    "51": "Transportation and logistics",
    "52": "Transportation and logistics",
    "53": "Transportation and logistics",
    "55": "Tourism and hospitality",
    "56": "Food and beverage",
    "58": "Technology and IT services",
    "59": "Creative and digital services",
    "60": "Creative and digital services",
    "61": "Technology and IT services",
    "62": "Technology and IT services",
    "63": "Technology and IT services",
    "64": "Financial & Insurance",
    "65": "Financial & Insurance",
    "66": "Financial & Insurance",
    "68": "Real Estate",
    "69": "Professional & Consulting",
    "70": "Professional & Consulting",
    "71": "Professional & Consulting",
    "72": "Professional & Consulting",
    "73": "Creative and digital services",
    "74": "Creative and digital services",
    "75": "Healthcare",
    "77": "Administrative & Support",
    "78": "Administrative & Support",
    "79": "Tourism and hospitality",
    "80": "Administrative & Support",
    "81": "Administrative & Support",
    "82": "Administrative & Support",
    "84": "Public Administration",
    "85": "Education and training",
    "86": "Healthcare",
    "87": "Healthcare",
    "88": "Healthcare",
    "90": "Creative and digital services",
    "91": "Creative and digital services",
    "92": "Arts & Recreation",
    "93": "Arts & Recreation",
    "94": "Community & Membership",
    "95": "Repair and maintenance",
    "96": "Beauty and personal care",
    "97": "Household Services",
}

# Verified exact CSIC 3-digit parent -> SmartRobor taxonomy category ID
# Provenance: UN ISIC Rev.4 / NIS Cambodia CSIC 3-digit groups verified against taxonomy.json
EXACT_PREFIX3_TO_CATEGORY: dict[str, tuple[str, str]] = {
    # Agriculture (exact taxonomy IDs)
    "011": ("011", "ISIC 011 Growing of non-perennial crops"),
    "012": ("012", "ISIC 012 Growing of perennial crops"),
    "013": ("013", "ISIC 013 Plant propagation"),
    "014": ("014", "ISIC 014 Animal production"),
    "016": ("016", "ISIC 016 Support activities to agriculture"),
    # Manufacturing -> factory
    **{
        code: ("factory", f"ISIC {code} Manufacturing")
        for code in (
            "101", "102", "103", "104", "105", "106", "107", "108",
            "110", "131", "139", "141", "142", "143", "151", "152",
            "161", "162", "170", "181", "201", "202", "210", "221",
            "222", "231", "239", "241", "242", "251", "259", "261",
            "262", "263", "264", "271", "272", "274", "275", "279",
            "281", "282", "291", "292", "293", "301", "309", "310",
            "321", "329", "331",
        )
    },
    # Construction -> taxonomy MoC construction groups (410, 421, 422, 429, 431, 432, 433, 439)
    "410": ("410", "ISIC 410 Construction of buildings"),
    "421": ("421", "ISIC 421 Construction of roads and railways"),
    "422": ("422", "ISIC 422 Construction of utility projects"),
    "429": ("429", "ISIC 429 Construction of other civil engineering projects"),
    "431": ("431", "ISIC 431 Demolition and site preparation"),
    "432": ("432", "ISIC 432 Electrical, plumbing and construction installation"),
    "433": ("433", "ISIC 433 Building completion and finishing"),
    "439": ("439", "ISIC 439 Other specialized construction activities"),
    # Automotive
    "451": ("car", "ISIC 451 Sale of motor vehicles"),
    "452": ("car_repair", "ISIC 452 Maintenance and repair of motor vehicles"),
    "453": ("car_parts", "ISIC 453 Sale of motor vehicle parts and accessories"),
    "454": ("motorcycle", "ISIC 454 Sale, maintenance and repair of motorcycles"),
    # Wholesale -> taxonomy MoC wholesale groups
    "461": ("461", "ISIC 461 Wholesale on a fee or contract basis"),
    "462": ("462", "ISIC 462 Wholesale of agricultural raw materials and live animals"),
    "463": ("463", "ISIC 463 Wholesale of food, beverages and tobacco"),
    "464": ("464", "ISIC 464 Wholesale of household goods"),
    "465": ("465", "ISIC 465 Wholesale of machinery, equipment and supplies"),
    "466": ("466", "ISIC 466 Other specialized wholesale"),
    "469": ("469", "ISIC 469 Non-specialized wholesale trade"),
    # Retail
    "471": ("convenience", "ISIC 471 Retail sale in non-specialized stores"),
    "472": ("market", "ISIC 472 Retail sale of food, beverages and tobacco in specialized stores"),
    "473": ("fuel", "ISIC 473 Retail sale of automotive fuel"),
    "474": ("electronics", "ISIC 474 Retail sale of ICT equipment in specialized stores"),
    "475": ("hardware", "ISIC 475 Retail sale of other household equipment"),
    "476": ("books", "ISIC 476 Retail sale of cultural and recreation goods"),
    "477": ("clothes", "ISIC 477 Retail sale of other goods (apparel/pharma/cosmetics)"),
    "478": ("market", "ISIC 478 Retail sale via stalls and markets"),
    "479": ("479", "ISIC 479 Retail trade not in stores (online/mail order)"),
    # Transportation & logistics
    "491": ("491", "ISIC 491 Transport via railways"),
    "492": ("492", "ISIC 492 Other land transport"),
    "493": ("493", "ISIC 493 Transport via pipeline"),
    "501": ("office_logistics", "ISIC 501 Sea and coastal water transport"),
    "502": ("office_logistics", "ISIC 502 Inland water transport"),
    "511": ("office_logistics", "ISIC 511 Passenger air transport"),
    "512": ("office_logistics", "ISIC 512 Freight air transport"),
    "521": ("office_logistics", "ISIC 521 Warehousing and storage"),
    "522": ("office_logistics", "ISIC 522 Support activities for transportation"),
    "531": ("office_logistics", "ISIC 531 Postal activities"),
    "532": ("office_logistics", "ISIC 532 Courier activities"),
    # Accommodation & Food
    "551": ("hotel", "ISIC 551 Short term accommodation activities"),
    "552": ("guest_house", "ISIC 552 Camping grounds and recreational parks"),
    "559": ("guest_house", "ISIC 559 Other accommodation"),
    "561": ("restaurant", "ISIC 561 Restaurants and mobile food service activities"),
    "562": ("restaurant", "ISIC 562 Event catering and other food service"),
    "563": ("cafe", "ISIC 563 Beverage serving activities"),
    # ICT / Tech
    "611": ("office_telecommunication", "ISIC 611 Wired telecommunications"),
    "612": ("office_telecommunication", "ISIC 612 Wireless telecommunications"),
    "619": ("office_telecommunication", "ISIC 619 Other telecommunications"),
    "620": ("office_it", "ISIC 620 Computer programming, consultancy and related activities"),
    "631": ("office_it", "ISIC 631 Data processing, hosting and web portals"),
    # Finance
    "641": ("bank", "ISIC 641 Monetary intermediation"),
    "649": ("office_financial", "ISIC 649 Other financial service activities"),
    "651": ("office_insurance", "ISIC 651 Insurance"),
    "661": ("office_financial", "ISIC 661 Activities auxiliary to financial service"),
    # Real Estate
    "681": ("office_estate_agent", "ISIC 681 Real estate activities with own or leased property"),
    "682": ("office_estate_agent", "ISIC 682 Real estate activities on a fee or contract basis"),
    # Professional & Creative
    "691": ("office_lawyer", "ISIC 691 Legal activities"),
    "692": ("office_accountant", "ISIC 692 Accounting, bookkeeping and auditing"),
    "701": ("office_company", "ISIC 701 Activities of head offices"),
    "702": ("office_consulting", "ISIC 702 Management consultancy activities"),
    "711": ("office_architect", "ISIC 711 Architectural and engineering activities"),
    "731": ("office_advertising_agency", "ISIC 731 Advertising"),
    "732": ("office_consulting", "ISIC 732 Market research and public opinion polling"),
    "741": ("craft", "ISIC 741 Specialized design activities"),
    "771": ("car_rental", "ISIC 771 Renting and leasing of motor vehicles"),
    "791": ("office_travel_agent", "ISIC 791 Travel agency and tour operator activities"),
    "799": ("office_travel_agent", "ISIC 799 Other reservation service and related activities"),
    # Education (exact taxonomy IDs)
    "851": ("851", "ISIC 851 Pre-primary and primary education"),
    "852": ("852", "ISIC 852 Secondary education"),
    "853": ("853", "ISIC 853 Higher education"),
    "854": ("854", "ISIC 854 Other education"),
    "855": ("855", "ISIC 855 Educational support activities"),
    # Healthcare
    "861": ("hospital", "ISIC 861 Hospital activities"),
    "862": ("clinic", "ISIC 862 Medical and dental practice activities"),
    "869": ("clinic", "ISIC 869 Other human health activities"),
    # Repair
    "951": ("computer", "ISIC 951 Repair of computers and communication equipment"),
}

# Specific 5-digit overrides where 5-digit CSIC refines the 3-digit parent accurately
EXACT_CODE5_OVERRIDES: dict[str, tuple[str, str]] = {
    "56102": ("fast_food", "CSIC 56102 Fast food / takeaway stalls"),
    "56301": ("bar", "CSIC 56301 Bars and nightclubs"),
    "56302": ("cafe", "CSIC 56302 Coffee shops and beverage cafes"),
    "55102": ("guest_house", "CSIC 55102 Guesthouses"),
    "47111": ("supermarket", "CSIC 47111 Supermarkets and hypermarkets"),
    "47112": ("convenience", "CSIC 47112 Minimarts and convenience stores"),
    "47721": ("pharmacy", "CSIC 47721 Pharmacies and medical goods retail"),
    "47722": ("cosmetics", "CSIC 47722 Cosmetics and toilet articles retail"),
    "47711": ("clothes", "CSIC 47711 Clothing retail"),
    "47411": ("computer", "CSIC 47411 Computer and peripheral retail"),
    "47412": ("mobile_phone", "CSIC 47412 Mobile phone and telecom retail"),
    "96020": ("hairdresser", "CSIC 96020 Hairdressing and other beauty treatment"),
    "96021": ("beauty", "CSIC 96021 Beauty salons and spas"),
}

# Bilingual normalized text rules for codes not covered by exact verified CSIC rules
KEYWORD_RULES: list[tuple[str, str, str]] = [
    ("cafe", r"កាហ្វេ|កាហ្វែ|coffee|café|cafe|tea shop|តែគុជ", "Khmer/English coffee/beverage keyword"),
    ("fast_food", r"អាហាររហ័ស|fast\s*food|takeaway", "Khmer/English fast food keyword"),
    ("restaurant", r"ភោជនីយដ្ឋាន|ហាងអាហារ|restaurant|catering|ម្ហូប", "Khmer/English restaurant/food service keyword"),
    ("hotel", r"សណ្ឋាគារ|hotel|resort|រីសត", "Khmer/English hotel/resort keyword"),
    ("guest_house", r"ផ្ទះសំណាក់|guest\s*house|hostel|lodging", "Khmer/English guesthouse keyword"),
    ("pharmacy", r"ឱសថ|pharmacy|drugstore|ថ្នាំពេទ្យ", "Khmer/English pharmacy keyword"),
    ("clinic", r"គ្លីនិក|ព្យាបាល|clinic|dental|ទន្តពេទ្យ|សុខភាព", "Khmer/English clinic/healthcare keyword"),
    ("clothes", r"សម្លៀកបំពាក់|ខោអាវ|garment|apparel|clothing|វាយនភណ្ឌ", "Khmer/English clothing/apparel keyword"),
    ("car_repair", r"ជួសជុលរថយន្ត|car\s*repair|garage|យានដ្ឋាន", "Khmer/English vehicle repair keyword"),
    ("computer", r"ជួសជុលកុំព្យូទ័រ|កុំព្យូទ័រ|computer|laptop|software|កម្មវិធី", "Khmer/English IT/computer keyword"),
    ("mobile_phone", r"ទូរស័ព្ទ|mobile\s*phone|smartphone", "Khmer/English mobile phone keyword"),
    ("hairdresser", r"កាត់សក់|សាឡន|សម្ផស្ស|salon|hairdress|beauty|spa|ស្ប៉ា", "Khmer/English beauty/salon keyword"),
    ("office_logistics", r"ដឹកជញ្ជូន|ឃ្លាំង|logistics|freight|warehouse|shipping|courier", "Khmer/English logistics/transport keyword"),
    ("office_estate_agent", r"អចលនទ្រព្យ|real\s*estate|property", "Khmer/English real estate keyword"),
    ("office_travel_agent", r"ទេសចរណ៍|travel|tour\s*operator", "Khmer/English travel/tourism keyword"),
    ("office_advertising_agency", r"ផ្សាយពាណិជ្ជកម្ម|advertising|marketing|media", "Khmer/English advertising keyword"),
    ("bakery", r"នំបុ័ង|នំ|bakery|pastry", "Khmer/English bakery keyword"),
    ("furniture", r"គ្រឿងសង្ហារិម|furniture", "Khmer/English furniture keyword"),
    ("jewelry", r"គ្រឿងអលង្ការ|មាស|ពេជ្រ|jewelry|gold", "Khmer/English jewelry keyword"),
    ("laundry", r"បោកគក់|laundry|dry\s*clean", "Khmer/English laundry keyword"),
]


def clean_activity_text(text: str) -> str:
    """Normalize Khmer/English MoC activity descriptions (strip zero-width spaces and footnote markers)."""
    s = unicodedata.normalize("NFKC", str(text or ""))
    s = re.sub(r"[\u200b-\u200f\ufeff]", "", s)
    # Strip trailing Khmer/ASCII footnote tags like (១), (២), (3), ២)
    s = re.sub(r"\s*\(?[០-៩0-9]+\)?\s*$", "", s)
    s = " ".join(s.casefold().split())
    return s


def _valid_taxonomy_ids() -> set[str]:
    return {r["id"] for r in taxonomy}


def _semantic_match_batch(texts: list[str], tax_rows: list[dict]) -> list[tuple[str | None, float]]:
    """Run local multilingual E5 semantic matching (or fallback to difflib fuzzy ratio)."""
    if not texts:
        return []
    tax_labels = [
        f"{r.get('name_en') or r.get('name') or r['id']} {r.get('name_km') or ''} {r.get('group') or ''} {' '.join(r.get('synonyms', []))}"
        for r in tax_rows
    ]
    tax_ids = [r["id"] for r in tax_rows]
    try:
        from src.v5.knowledge import embed

        t_vecs = np.array(embed(tax_labels, "passage: "), dtype="float32")
        q_vecs = np.array(embed(texts, "query: "), dtype="float32")
        sims = q_vecs @ t_vecs.T
        out = []
        for row in sims:
            best_idx = int(np.argmax(row))
            out.append((tax_ids[best_idx], round(float(row[best_idx]), 4)))
        return out
    except Exception:
        # Pure Python fuzzy fallback if embedding model is unavailable
        out = []
        norm_labels = [clean_activity_text(lbl) for lbl in tax_labels]
        for txt in texts:
            nt = clean_activity_text(txt)
            best_id, best_score = None, 0.0
            for tid, lbl in zip(tax_ids, norm_labels):
                r = difflib.SequenceMatcher(None, nt, lbl).ratio()
                if r > best_score:
                    best_score = r
                    best_id = tid
            out.append((best_id, round(best_score, 4)))
        return out


def build_classification_table(use_embeddings: bool = True) -> pd.DataFrame:
    """Build hierarchical V6.6 classification table over all 1,007 MoC codes (120,009 records)."""
    valid_ids = _valid_taxonomy_ids()
    with connect() as c:
        acts = pd.read_sql_query(
            """
            SELECT code,
                   MIN(description) AS example,
                   COUNT(*) AS records,
                   COUNT(DISTINCT description) AS variants
            FROM activities
            GROUP BY code
            ORDER BY code
            """,
            c,
        )

    rows = []
    unresolved_indices = []
    unresolved_texts = []

    for idx, r in acts.iterrows():
        code = str(r["code"]).strip()
        div2 = code[:2]
        parent3 = code[:3]
        example = str(r["example"] or "")
        norm_text = clean_activity_text(example)
        records = int(r["records"])
        variants = int(r["variants"])
        sector = ISIC_DIV2_SECTORS.get(div2, "Other")

        candidate = None
        status = "UNCLASSIFIED"
        stage = "none"
        confidence = 0.0
        reason = "No verified rule or match"

        # Stage 1: Exact 5-digit or 3-digit CSIC/ISIC verified mapping
        if code in EXACT_CODE5_OVERRIDES:
            cat_id, desc = EXACT_CODE5_OVERRIDES[code]
            candidate = cat_id if cat_id in valid_ids else sector.lower().replace(" ", "_")
            status = "EXACT_CODE"
            stage = "exact_5digit_csic"
            confidence = 0.95
            reason = desc
        elif parent3 in EXACT_PREFIX3_TO_CATEGORY:
            cat_id, desc = EXACT_PREFIX3_TO_CATEGORY[parent3]
            candidate = cat_id if cat_id in valid_ids else sector.lower().replace(" ", "_")
            # Flag highly polymorphic 3-digit codes (like 477 with 15 variants) for review if >10 variants
            if variants >= 12 and len(code) == 3:
                status = "MANUAL_REVIEW"
                stage = "exact_3digit_polymorphic"
                confidence = 0.75
                reason = f"{desc} ({variants} distinct descriptions — verify sub-codes)"
            else:
                status = "EXACT_CODE"
                stage = "exact_3digit_isic"
                confidence = 0.90 if len(code) == 5 else 0.88
                reason = desc
        else:
            # Stage 2: Normalized Khmer/English keyword & synonym rule matching
            matched_rule = None
            for cat_id, pat, rdesc in KEYWORD_RULES:
                if re.search(pat, norm_text, re.I):
                    matched_rule = (cat_id, rdesc)
                    break
            if matched_rule:
                cat_id, rdesc = matched_rule
                candidate = cat_id if cat_id in valid_ids else sector.lower().replace(" ", "_")
                status = "RULE_BASED"
                stage = "normalized_keyword"
                confidence = 0.80
                reason = rdesc
            else:
                unresolved_indices.append(len(rows))
                unresolved_texts.append(norm_text or code)

        rows.append(
            {
                "code": code,
                "div2": div2,
                "parent": parent3,
                "sector": sector,
                "example": example,
                "normalized_description": norm_text,
                "records": records,
                "variants": variants,
                "candidate": candidate,
                "status": status,
                "stage": stage,
                "confidence": confidence,
                "reason": reason,
            }
        )

    # Stage 3 & 4: Semantic / Fuzzy candidates for remaining unresolved codes (never auto-accepted!)
    if unresolved_indices:
        if use_embeddings:
            sem_matches = _semantic_match_batch(unresolved_texts, taxonomy)
        else:
            sem_matches = [(None, 0.0)] * len(unresolved_indices)
        for row_idx, (best_id, sim) in zip(unresolved_indices, sem_matches):
            rec = rows[row_idx]
            if best_id and sim >= 0.86:
                rec["candidate"] = best_id
                rec["status"] = "SEMANTIC_CANDIDATE"
                rec["stage"] = "multilingual_e5_semantic"
                rec["confidence"] = sim
                rec["reason"] = f"High-similarity multilingual semantic candidate (cosine={sim:.3f}) — requires human review before promotion."
            elif best_id and sim >= 0.835:
                rec["candidate"] = best_id
                rec["status"] = "MANUAL_REVIEW"
                rec["stage"] = "borderline_semantic"
                rec["confidence"] = sim
                rec["reason"] = f"Borderline semantic candidate (cosine={sim:.3f}) — manual reviewer verification required."
            else:
                rec["candidate"] = None
                rec["status"] = "UNCLASSIFIED"
                rec["stage"] = "unclassified"
                rec["confidence"] = sim
                rec["reason"] = f"Below strict semantic threshold 0.835 (max={sim:.3f}); retained unclassified."

    df = pd.DataFrame(rows)
    DATA_V66.mkdir(parents=True, exist_ok=True)
    OUT_V66.mkdir(parents=True, exist_ok=True)
    df.to_csv(DATA_V66 / "activity_mapping_v66.csv", index=False)
    return df


@lru_cache(1)
def load_classification_table() -> list[dict]:
    path = DATA_V66 / "activity_mapping_v66.csv"
    if not path.exists():
        build_classification_table(use_embeddings=True)
    with path.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["records"] = int(r["records"])
        r["variants"] = int(r["variants"])
        r["confidence"] = float(r["confidence"]) if r.get("confidence") else 0.0
        r["candidate"] = r["candidate"] or None
    return rows


def get_reviewer_overrides() -> dict[str, dict]:
    """Read researcher-approved/rejected/corrected mapping decisions from isolated SQLite store."""
    with database() as db:
        rows = db.execute(
            "SELECT ref, decision, value, actor, at FROM judgments WHERE kind='mapping_v66' ORDER BY rowid ASC"
        ).fetchall()
    out = {}
    for row in rows:
        out[row["ref"]] = {
            "decision": row["decision"],
            "chosen_category": row["value"],
            "reviewer": row["actor"],
            "reviewed_at": row["at"],
        }
    return out


def save_reviewer_decision(
    actor: str,
    code: str,
    decision: Literal["approve", "reject", "correct", "unclassified"],
    category: str | None = None,
) -> dict:
    """Persist researcher mapping decision without altering original MoC activity records."""
    valid_codes = {r["code"] for r in load_classification_table()}
    if code not in valid_codes:
        raise ValueError(f"Unknown MoC activity code: {code}")
    if decision in ("approve", "correct") and not category:
        raise ValueError("Category is required when approving or correcting a mapping.")
    with database() as db:
        db.execute(
            "INSERT INTO judgments(actor, kind, ref, decision, value) VALUES(?,?,?,?,?)",
            (actor, "mapping_v66", code, decision, category),
        )
        log(db, actor, f"mapping_v66 {decision}", code)
    return {
        "saved": True,
        "code": code,
        "decision": decision,
        "category": category,
        "resulting_status": (
            "VERIFIED"
            if decision in ("approve", "correct")
            else "UNCLASSIFIED"
            if decision == "unclassified"
            else "MANUAL_REVIEW"
        ),
        "original_records_modified": False,
        "automatic_retraining": False,
    }


def merged_mappings() -> list[dict]:
    """Combine base hierarchical pipeline results with authorized reviewer overrides."""
    base = load_classification_table()
    overrides = get_reviewer_overrides()
    out = []
    for row in base:
        item = dict(row)
        ov = overrides.get(row["code"])
        if ov:
            item["review"] = ov
            if ov["decision"] in ("approve", "correct"):
                item["status"] = "VERIFIED"
                item["final_category"] = ov["chosen_category"]
            elif ov["decision"] == "unclassified":
                item["status"] = "UNCLASSIFIED"
                item["final_category"] = None
            else:
                item["status"] = "MANUAL_REVIEW"
                item["final_category"] = None
        else:
            item["review"] = None
            item["final_category"] = (
                row["candidate"] if row["status"] in ("EXACT_CODE", "RULE_BASED") else None
            )
        out.append(item)
    return out


def coverage_summary() -> dict:
    """Compute honest before (V6.5) vs after (V6.6) coverage for both distinct codes and total records."""
    v65_df = pd.read_csv(V65_DATA / "activity_mapping.csv")
    v65_total_codes = int(len(v65_df))
    v65_total_records = int(v65_df["records"].sum())
    v65_mapped_codes = int((v65_df["status"] != "unclassified").sum())
    v65_mapped_records = int(v65_df.loc[v65_df["status"] != "unclassified", "records"].sum())

    rows = merged_mappings()
    by_status = {s: {"codes": 0, "records": 0} for s in STATUS_ORDER}
    for r in rows:
        st = r["status"] if r["status"] in by_status else "UNCLASSIFIED"
        by_status[st]["codes"] += 1
        by_status[st]["records"] += r["records"]

    total_codes = len(rows)
    total_records = sum(r["records"] for r in rows)

    # Strictly separate deterministic/verified coverage from unverified semantic candidates
    deterministic_codes = sum(by_status[s]["codes"] for s in ("VERIFIED", "EXACT_CODE", "RULE_BASED"))
    deterministic_records = sum(by_status[s]["records"] for s in ("VERIFIED", "EXACT_CODE", "RULE_BASED"))
    candidate_codes = by_status["SEMANTIC_CANDIDATE"]["codes"] + by_status["MANUAL_REVIEW"]["codes"]
    candidate_records = by_status["SEMANTIC_CANDIDATE"]["records"] + by_status["MANUAL_REVIEW"]["records"]

    return {
        "total_distinct_codes": total_codes,
        "total_activity_records": total_records,
        "before_v6_5": {
            "suggested_codes": v65_mapped_codes,
            "suggested_code_pct": round(100.0 * v65_mapped_codes / total_codes, 2),
            "suggested_records": v65_mapped_records,
            "suggested_record_pct": round(100.0 * v65_mapped_records / total_records, 2),
            "unclassified_codes": v65_total_codes - v65_mapped_codes,
            "unclassified_records": v65_total_records - v65_mapped_records,
        },
        "after_v6_6": {
            "verified_codes": by_status["VERIFIED"]["codes"],
            "verified_records": by_status["VERIFIED"]["records"],
            "deterministic_mapped_codes": deterministic_codes,
            "deterministic_code_pct": round(100.0 * deterministic_codes / total_codes, 2),
            "deterministic_mapped_records": deterministic_records,
            "deterministic_record_pct": round(100.0 * deterministic_records / total_records, 2),
            "pending_review_codes": candidate_codes,
            "pending_review_records": candidate_records,
            "unclassified_codes": by_status["UNCLASSIFIED"]["codes"],
            "unclassified_records": by_status["UNCLASSIFIED"]["records"],
            "by_status": by_status,
        },
        "accuracy_note": (
            "Classification accuracy is reported ONLY against independently reviewed ground truth. "
            f"Currently {by_status['VERIFIED']['codes']} code(s) have researcher verification; "
            "SEMANTIC_CANDIDATE and MANUAL_REVIEW entries are never auto-accepted."
        ),
    }


def inspect_code_descriptions(code: str) -> dict:
    """Inspect all distinct original MoC activity descriptions for a specific code."""
    with connect() as c:
        rows = c.execute(
            """
            SELECT description, COUNT(*) AS count
            FROM activities
            WHERE code = ?
            GROUP BY description
            ORDER BY count DESC
            """,
            (code,),
        ).fetchall()
    return {
        "code": code,
        "distinct_descriptions": len(rows),
        "total_records": sum(r["count"] for r in rows),
        "descriptions": [{"description": r["description"], "records": r["count"]} for r in rows],
    }
