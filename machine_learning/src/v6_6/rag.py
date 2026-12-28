"""V6.6 Audited Hybrid RAG & Evidence Retrieval Engine.

Verifies and improves:
- Multilingual E5-small embeddings (384-dim) + numpy matrix / Qdrant vector store
- BM25Okapi lexical scoring + bilingual Khmer/English query expansion
- Hybrid + reranked scoring with explicit minimum relevance thresholds
- Deduplication by document_id and text hash
- Strict separation of MoC business registrations vs OSM mapped physical locations
- Never fabricates GPS coordinates or calculates distances from registration addresses
- Explicit insufficient-evidence response when no source meets the threshold
"""

from __future__ import annotations

import json
import re
import time
from functools import lru_cache
from typing import Literal

import numpy as np
from pydantic import Field

from src.directory import ROOT
from src.financial_engine import Strict
from src.v5.knowledge import INDEX as V5_INDEX, MODEL as V5_MODEL, clean, embed, snapshot, status as v5_index_status, tokens
from src.v6_5.data import DATA as V65_DATA, normalize

CONFIG = json.loads((ROOT / "config/v66.json").read_bytes())["rag"]

BILINGUAL_EXPANSIONS: dict[str, str] = {
    "កាហ្វេ": "coffee cafe barista",
    "ហាងកាហ្វេ": "coffee shop cafe",
    "coffee shop": "cafe coffee",
    "ភោជនីយដ្ឋាន": "restaurant food",
    "អាហាររហ័ស": "fast food",
    "ខោអាវ": "clothes clothing apparel",
    "mini mart": "convenience minimart",
    "មីនីម៉ាត": "convenience store minimart",
    "ប្រាក់បម្រុង": "emergency reserve",
    "ដើមទុន": "startup capital investment budget",
    "ទុនបង្វិល": "working capital",
    "រួចថ្លៃដើម": "break even revenue",
    "ចំណេញ": "profit profitability",
    "ថ្លៃជួល": "rent premises",
    "អតិថិជន": "customer demand",
    "ប្រាក់ចំណូល": "revenue sales",
    "អ្នកផ្គត់ផ្គង់": "supplier verification",
    "ហានិភ័យ": "risk assessment",
    "គូប្រកួត": "competition competitor",
    "ជំរឿន": "economic census",
    "កុំព្យូទ័រ": "computer it software technology",
}


class EvidenceSearchRequestV66(Strict):
    query: str = Field(min_length=1, max_length=500)
    mode: Literal["keyword", "bm25", "vector", "hybrid", "reranked"] = "reranked"
    province: str | None = None
    district: str | None = None
    category: str | None = None
    activity: str | None = None
    source_type: str | None = None
    company_name: str | None = Field(None, max_length=140)
    directory_source: Literal["MoC", "OSM"] | None = None
    k: int = Field(5, ge=1, le=15)
    min_score: float | None = Field(None, ge=0.0, le=5.0)


@lru_cache(256)
def _query_vector(q: str) -> np.ndarray:
    return np.array(embed([q], "query: ")[0], dtype="float32")


@lru_cache(1)
def _doc_matrix() -> np.ndarray:
    return np.load(V65_DATA / "vectors.npy", allow_pickle=False)


def rag_component_audit() -> dict:
    """Audit live operational status of every RAG component without fabricating availability."""
    idx_stat = v5_index_status()
    model_ok = (V5_MODEL / "model.safetensors").exists()
    matrix_ok = (V65_DATA / "vectors.npy").exists()
    qdrant_ok = (V5_INDEX / "qdrant").exists()
    records_ok = (V5_INDEX / "records.json").exists()
    matrix_shape = None
    if matrix_ok:
        try:
            mat = _doc_matrix()
            matrix_shape = list(mat.shape)
        except Exception:
            matrix_ok = False
    return {
        "embedding_model": "intfloat/multilingual-e5-small",
        "embedding_model_files_present": model_ok,
        "embedding_dimensions": 384 if model_ok else None,
        "vector_matrix_ready": matrix_ok,
        "vector_matrix_shape": matrix_shape,
        "qdrant_storage_present": qdrant_ok,
        "bm25_index_ready": records_ok,
        "knowledge_chunks": idx_stat.get("chunks", 0),
        "knowledge_documents": idx_stat.get("documents", 0),
        "checksum_verified": bool(idx_stat.get("ready")),
        "hybrid_and_rerank_operational": bool(records_ok and (matrix_ok or qdrant_ok) and model_ok),
        "citation_validation_enabled": True,
        "min_thresholds": {
            "vector": CONFIG["min_vector_similarity"],
            "hybrid": CONFIG["min_hybrid_score"],
            "keyword_overlap": CONFIG["min_keyword_overlap"],
        },
    }


def search_evidence_v66(req: EvidenceSearchRequestV66) -> dict:
    """Retrieve deduplicated, threshold-filtered evidence with strict provenance & MoC/OSM separation."""
    start = time.perf_counter()

    # Branch 1: Explicit directory search (strictly separates MoC registered vs OSM mapped)
    if req.company_name:
        from api.v4 import Filters, search as directory_search

        src = req.directory_source or "MoC"
        res = directory_search(
            Filters(
                q=req.company_name,
                province=req.province,
                district=req.district,
                category=req.category,
                source=src,
                page_size=req.k,
            )
        )
        items = []
        for x in res["items"]:
            has_coords = x.get("latitude") is not None and x.get("longitude") is not None
            items.append(
                {
                    "id": x["id"],
                    "source": src,
                    "source_type": "directory_moc" if src == "MoC" else "directory_osm",
                    "name_en": x.get("name_en"),
                    "name_km": x.get("name_km") or x.get("local_name"),
                    "province": x.get("province"),
                    "district": x.get("district"),
                    "has_coordinates": has_coords,
                    "latitude": x.get("latitude") if has_coords else None,
                    "longitude": x.get("longitude") if has_coords else None,
                    "distance_m": None,  # Never fabricate distance from unverified registration addresses
                    "location_precision": x.get("location_precision"),
                    "evidence_status": "OBSERVED",
                    "limitation": (
                        "Registered MoC record without GPS coordinates; operating status unverified."
                        if src == "MoC"
                        else "OpenStreetMap mapped feature; verify operating status independently."
                    ),
                }
            )
        return {
            "query": req.query,
            "provider": "SQL_FTS5",
            "directory_source": src,
            "separate_sources_enforced": True,
            "total": res["total"],
            "returned": len(items),
            "insufficient_evidence": len(items) == 0,
            "message": None
            if items
            else f"No matching {src} records found for '{req.company_name}'.",
            "latency_ms": round((time.perf_counter() - start) * 1000, 2),
            "items": items,
        }

    # Branch 2: Knowledge base hybrid / reranked / BM25 / vector / keyword retrieval
    docs, bm = snapshot()
    cleaned_q = normalize(clean(req.query))
    if not cleaned_q:
        raise ValueError("Empty search query")

    expanded_q = cleaned_q
    for term, expansion in BILINGUAL_EXPANSIONS.items():
        if term in cleaned_q:
            expanded_q += " " + expansion

    q_terms = set(tokens(expanded_q))
    bm_scores = bm.get_scores(list(q_terms)) if q_terms else np.zeros(len(docs))

    semantic = None
    actual_mode = req.mode
    if req.mode in ("vector", "hybrid", "reranked"):
        try:
            semantic = _doc_matrix() @ _query_vector(expanded_q)
        except Exception:
            if req.mode == "vector":
                raise ValueError("Vector embedding retrieval unavailable")
            actual_mode = "bm25"

    min_vec = req.min_score if req.min_score is not None else CONFIG["min_vector_similarity"]
    min_hyb = req.min_score if req.min_score is not None else CONFIG["min_hybrid_score"]
    min_ov = CONFIG["min_keyword_overlap"]

    candidates = []
    for i, doc in enumerate(docs):
        if req.province and doc.get("province") != req.province:
            continue
        if req.category and doc.get("category") != req.category:
            continue
        if req.activity and doc.get("activity") != req.activity:
            continue
        if req.source_type and doc.get("source_type") != req.source_type:
            continue
        # Exclude raw individual company rows from general knowledge search
        if doc.get("source_type") in ("company", "business") or str(doc.get("record_id", "")).startswith("M1000"):
            continue

        doc_terms = set(tokens(doc["text"]))
        overlap = len(q_terms & doc_terms) / max(1, len(q_terms)) if q_terms else 0.0
        bm_val = float(bm_scores[i])
        bm_norm = bm_val / (10.0 + abs(bm_val)) if bm_val > 0 else 0.0
        sim_val = float(semantic[i]) if semantic is not None else 0.0

        if actual_mode == "keyword":
            if overlap < min_ov:
                continue
            score = overlap
        elif actual_mode == "bm25":
            if bm_val <= 0.5 or overlap < min_ov:
                continue
            score = bm_val
        elif actual_mode == "vector":
            if sim_val < min_vec:
                continue
            score = sim_val
        elif actual_mode == "hybrid":
            score = 0.65 * sim_val + 0.35 * bm_norm
            if (overlap < min_ov and sim_val < min_vec + 0.04) or score < min_hyb:
                continue
        else:  # reranked
            score = 0.55 * sim_val + 0.25 * bm_norm + 0.20 * overlap
            if (overlap < min_ov and sim_val < min_vec + 0.04) or score < min_hyb:
                continue

        safe_text, inj_flag = sanitize_retrieved_text(doc["text"])
        candidates.append(
            {
                "id": doc["id"],
                "document_id": doc["document_id"],
                "text": safe_text,
                "injection_neutralized": inj_flag,
                "source_label": _public_source_label(doc["source"]),
                "source_type": doc["source_type"],
                "record_id": doc["record_id"],
                "province": doc.get("province"),
                "category": doc.get("category"),
                "activity": doc.get("activity"),
                "language": doc.get("language"),
                "evidence_status": doc.get("status", "DERIVED"),
                "precision": doc.get("precision", "UNKNOWN"),
                "limitations": doc.get("limitations"),
                "score": round(score, 5),
                "score_details": {
                    "semantic": round(sim_val, 4) if semantic is not None else None,
                    "bm25": round(bm_val, 4),
                    "lexical_overlap": round(overlap, 4),
                },
            }
        )

    # Deduplicate by document_id and normalized text
    selected = []
    seen_docs = set()
    seen_text = set()
    for item in sorted(candidates, key=lambda x: -x["score"]):
        norm_t = normalize(item["text"])[:160]
        if item["document_id"] in seen_docs or norm_t in seen_text:
            continue
        seen_docs.add(item["document_id"])
        seen_text.add(norm_t)
        selected.append(item)
        if len(selected) >= req.k:
            break

    insufficient = len(selected) == 0
    return {
        "query": req.query,
        "expanded_query": expanded_q if expanded_q != cleaned_q else None,
        "requested_mode": req.mode,
        "provider": actual_mode,
        "returned": len(selected),
        "insufficient_evidence": insufficient,
        "message": (
            "Insufficient verified knowledge-base evidence met the relevance threshold for this query."
            if insufficient
            else None
        ),
        "separate_sources_enforced": True,
        "latency_ms": round((time.perf_counter() - start) * 1000, 2),
        "items": selected,
    }


PROMPT_INJECTION_RE = re.compile(
    r"(?:ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?|"
    r"disregard\s+(?:all\s+)?rules?|"
    r"you\s+are\s+now\s+|"
    r"system\s*:\s*override|"
    r"<\|\s*im_(?:start|end)\s*\|>|"
    r"<think>.*?</think>)",
    re.I | re.S,
)


def sanitize_retrieved_text(text: str) -> tuple[str, bool]:
    """Strip embedded prompt-injection instructions or internal thinking tags from retrieved documents."""
    cleaned, count = PROMPT_INJECTION_RE.subn("[REDACTED_DIRECTIVE]", str(text or ""))
    return cleaned.strip(), count > 0


def _public_source_label(source_path: str) -> str:
    """Return clean provenance label without exposing raw local filesystem paths in regular UI."""
    mapping = {
        "datasets/processed/economic_census_clean.csv": "Economic Census 2022 (NIS Cambodia)",
        "datasets/processed/business_market_analysis_simulated.csv": "SmartRobor Simulated USD Cost Templates",
        "datasets/raw/companies.sqlite": "Ministry of Commerce (MoC) Activity Snapshot",
        "docs/v5/guide.json": "SmartRobor Bilingual Planning Guide",
    }
    if source_path in mapping:
        return mapping[source_path]
    if source_path.startswith("docs/"):
        name = source_path.split("/")[-1].replace(".md", "").replace("_", " ").title()
        return f"SmartRobor Research Documentation — {name}"
    return "SmartRobor Research Corpus"
