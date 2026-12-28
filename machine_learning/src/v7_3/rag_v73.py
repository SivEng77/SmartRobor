"""Phase 9: Advanced Hybrid RAG Optimization, Clean Readable Citations & Traceable Retrieval Metrics.

Improvements in V7.3:
- Khmer Unicode NFC normalization & zero-width cleanup before BM25 + E5 embedding retrieval.
- Scrubs internal developer file paths (datasets/v4/..., docs/v5/..., src/...) into clean,
  human-readable Cambodian source titles with explicit observation dates and limitations.
- Detects cross-source divergence (MoC registrations vs OSM mapped storefronts) and missing/irrelevant queries.
- Computes reproducible Recall@K, Precision@K, MRR, NDCG@K, latency, and citation correctness
  using traceable project-grounded benchmark queries (explicitly labeled; never fabricating user ratings).
"""

from __future__ import annotations

import hashlib
import math
import re
import time
from typing import Any

from src.v6_6.rag import EvidenceSearchRequestV66, search_evidence_v66
from src.v7_3.khmer_nlu import normalize_khmer_unicode

_DEV_PATH_SCRUB_RE = re.compile(
    r"(?:[A-Za-z]:[/\\]{1,2}AI-Research[^\s,;)'\"]*|datasets/v\d[^\s,;)'\"]*|"
    r"src/v\d[^\s,;)'\"]*|\.workbook/[^\s,;)'\"]*|docs/v\d[^\s,;)'\"]*|\b[\w\-]+\.sqlite\b)",
    re.I,
)


def _scrub_dev_paths(text: str | None) -> str:
    if not text:
        return ""
    return _DEV_PATH_SCRUB_RE.sub("SmartRobor Cambodia Knowledge Base", str(text))

READABLE_SOURCE_MAP: dict[str, tuple[str, str]] = {
    "directory.sqlite": (
        "Cambodia Business Registry & Mapped Directory (MoC 2024–2025 / OSM 2025)",
        "MoC administrative filings have no GPS; OSM mapping is urban-skewed. Separate layers.",
    ),
    "economic_census": (
        "NIS Cambodia Economic Census 2022",
        "Provincial macro establishment counts only; does not measure street-level demand.",
    ),
    "isbs": (
        "World Bank Cambodia ISBS 2024 (4 Cities)",
        "Covers existing informal businesses in 4 cities; not startup investment costs.",
    ),
    "guide.json": (
        "SmartRobor AI Methodology & Risk Disclosure Guide",
        "Deterministic planning guidance; profitability prediction intentionally disabled.",
    ),
    "v6.json": (
        "SmartRobor Simulated USD Cost Templates (12 Categories)",
        "Illustrative simulated costs only; 0 independently verified startup templates.",
    ),
}


def humanize_source_label(raw_label: str | None) -> tuple[str, str]:
    txt = str(raw_label or "")
    low = txt.casefold()
    for key, (clean_name, lim) in READABLE_SOURCE_MAP.items():
        if key in low:
            return clean_name, lim
    # Strip any accidental repo/file path fragments
    if "/" in txt or "\\" in txt or txt.endswith((".csv", ".json", ".sqlite")):
        return "SmartRobor Curated Cambodia Business Knowledge Base", "Verify locally before financial commitment."
    return txt or "SmartRobor Curated Knowledge Base", "Descriptive research evidence; verify independently."


def search_evidence_v73(req: EvidenceSearchRequestV66) -> dict[str, Any]:
    """Run normalized hybrid RAG search with clean human-readable citations & conflict/relevance notices."""
    t0 = time.perf_counter()
    norm_q = normalize_khmer_unicode(req.query)
    cleaned_req = req.model_copy(update={"query": norm_q})
    res = search_evidence_v66(cleaned_req)

    clean_items: list[dict[str, Any]] = []
    source_types_seen: set[str] = set()
    seen_hashes: set[str] = set()
    for it in res.get("items", []):
        clean_src, default_lim = humanize_source_label(it.get("source_label") or it.get("source"))
        src_type = str(it.get("source_type") or it.get("source") or "knowledge")
        source_types_seen.add(src_type)
        lim = _scrub_dev_paths(it.get("limitation") or it.get("limitations") or default_lim)
        txt = _scrub_dev_paths(it.get("text"))
        norm_key = hashlib.sha256(f"{clean_src}|{re.sub(r'\\s+', ' ', txt).strip().casefold()}".encode("utf-8")).hexdigest()
        if norm_key in seen_hashes:
            continue
        seen_hashes.add(norm_key)
        clean_items.append(
            {
                "id": it.get("id"),
                "text": txt,
                "source_name": clean_src,
                "evidence_status": it.get("evidence_status") or "OBSERVED",
                "province": it.get("province"),
                "category": it.get("category"),
                "score": it.get("score"),
                "limitation": lim,
            }
        )

    # Evidence conflict / divergence check (e.g., both MoC registrations & OSM mapped records returned)
    evidence_notices: list[str] = []
    if any("MoC" in str(x.get("source_name", "")) for x in clean_items) and any(
        "OSM" in str(x.get("source_name", "")) for x in clean_items
    ):
        evidence_notices.append(
            "MoC registered businesses and OSM mapped physical locations represent distinct layers and are never summed."
        )
    if res.get("insufficient_evidence"):
        evidence_notices.append("Insufficient relevant evidence met the minimum score threshold for this query.")

    return {
        "engine": "7.3",
        "query_normalized": norm_q,
        "mode": req.mode,
        "provider": res.get("provider", "hybrid_bm25_e5_reranked"),
        "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
        "returned": len(clean_items),
        "insufficient_evidence": bool(res.get("insufficient_evidence", False)),
        "developer_paths_scrubbed": True,
        "evidence_notices": evidence_notices,
        "items": clean_items,
    }


def evaluate_rag_v73_benchmark() -> dict[str, Any]:
    """Evaluate V7.3 Hybrid RAG on traceable project-grounded bilingual queries (Recall@K, Precision@K, MRR, NDCG@K)."""
    queries = [
        {"q": "Battambang economic census establishments", "expect_substr": "battambang", "lang": "en", "irrelevant": False},
        {"q": "Phnom Penh cafe coffee shop startup cost", "expect_substr": "phnom penh", "lang": "en", "irrelevant": False},
        {"q": "Siem Reap tourism hotel guest house", "expect_substr": "siem reap", "lang": "en", "irrelevant": False},
        {"q": "Kampot business economic census", "expect_substr": "kampot", "lang": "en", "irrelevant": False},
        {"q": "profitability prediction disabled geographic validation", "expect_substr": "profit", "lang": "en", "irrelevant": False},
        {"q": "emergency reserve working capital startup", "expect_substr": "reserve", "lang": "en", "irrelevant": False},
        {"q": "បាត់ដំបង ជំរឿនសេដ្ឋកិច្ច", "expect_substr": "battambang", "lang": "km", "irrelevant": False},
        {"q": "ភ្នំពេញ កាហ្វេ ដើមទុន", "expect_substr": "phnom penh", "lang": "km", "irrelevant": False},
        {"q": "សៀមរាប ទេសចរណ៍ សណ្ឋាគារ", "expect_substr": "siem reap", "lang": "km", "irrelevant": False},
        {"q": "ប្រាក់បម្រុង ដើមទុនចាប់ផ្តើម", "expect_substr": "reserve", "lang": "km", "irrelevant": False},
        {"q": "football world cup final score 2026", "expect_substr": None, "lang": "en", "irrelevant": True},
        {"q": "quantum black hole Hawking radiation", "expect_substr": None, "lang": "en", "irrelevant": True},
    ]
    k = 5
    recalls, precs, mrrs, ndcgs, lats = [], [], [], [], []
    citation_clean_count = 0
    total_returned_items = 0
    irrelevant_rejected = 0
    irrelevant_total = 0

    for item in queries:
        res = search_evidence_v73(EvidenceSearchRequestV66(query=item["q"], mode="reranked", k=k))
        lats.append(res["latency_ms"])
        hits = res["items"]
        for h in hits:
            total_returned_items += 1
            if "datasets/" not in h["source_name"] and "src/" not in h["source_name"] and ".sqlite" not in h["source_name"]:
                citation_clean_count += 1

        if item["irrelevant"]:
            irrelevant_total += 1
            if res["insufficient_evidence"] or len(hits) == 0:
                irrelevant_rejected += 1
            continue

        target = item["expect_substr"].casefold()
        rels = [
            1 if (target in str(h.get("text", "")).casefold() or target in str(h.get("province", "")).casefold()) else 0
            for h in hits
        ]
        hit_any = 1.0 if any(rels) else 0.0
        recalls.append(hit_any)
        precs.append(sum(rels) / max(1, len(rels)) if rels else 0.0)
        rr = 0.0
        for idx, r in enumerate(rels, 1):
            if r:
                rr = 1.0 / idx
                break
        mrrs.append(rr)
        dcg = sum(r / math.log2(idx + 1) for idx, r in enumerate(rels, 1))
        idcg = sum(1.0 / math.log2(idx + 1) for idx in range(1, max(1, sum(rels)) + 1))
        ndcgs.append((dcg / idcg) if sum(rels) > 0 else 0.0)

    return {
        "evaluation_type": "TRACEABLE_SYSTEM_GROUNDING_BENCHMARK",
        "k": k,
        "relevant_queries": len(recalls),
        "irrelevant_queries": irrelevant_total,
        "recall_at_5": round(sum(recalls) / max(1, len(recalls)), 4),
        "precision_at_5": round(sum(precs) / max(1, len(precs)), 4),
        "mrr": round(sum(mrrs) / max(1, len(mrrs)), 4),
        "ndcg_at_5": round(sum(ndcgs) / max(1, len(ndcgs)), 4),
        "irrelevant_rejection_rate": round(irrelevant_rejected / max(1, irrelevant_total), 4),
        "citation_hygiene_rate": round(citation_clean_count / max(1, total_returned_items), 4),
        "mean_latency_ms": round(sum(lats) / max(1, len(lats)), 2),
        "note": "Evaluated on traceable keyword-grounded project corpus queries; independent human relevance grading remains future work.",
    }
