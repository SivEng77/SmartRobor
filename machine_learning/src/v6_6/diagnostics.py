"""V6.6 Live System Diagnostics & Complete Machine Learning Model Usage Audit."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from functools import lru_cache
from pathlib import Path

from src.directory import ROOT

from .classification import coverage_summary
from .finance import financial_evidence_audit
from .llm import ollama_status
from .rag import rag_component_audit


@lru_cache(1)
def audit_all_models() -> list[dict]:
    """Audit every serialized ML / embedding artifact in models/ and classify live vs research usage."""
    models_root = ROOT / "models"
    entries = []

    catalog_specs = {
        "models/business_clustering_model.pkl": (
            "KMeans (V1 Legacy)",
            False,
            False,
            "Research only",
            "Unsupervised clustering (no target)",
            "Legacy V1 artifact; superseded by V4 UTM grid clustering research.",
        ),
        "models/decision_tree_model.pkl": (
            "DecisionTreeClassifier (V1 Legacy)",
            False,
            False,
            "Disabled",
            "Retrospective existing-firm profit (ISBS)",
            "Legacy V1 artifact; geographic transfer failed.",
        ),
        "models/random_forest_model.pkl": (
            "RandomForestClassifier (V1 Legacy)",
            False,
            False,
            "Disabled",
            "Retrospective existing-firm profit (ISBS)",
            "Legacy V1 artifact; overfits city context.",
        ),
        "models/xgboost_model.pkl": (
            "XGBClassifier (V1 Legacy)",
            False,
            False,
            "Disabled",
            "Retrospective existing-firm profit (ISBS)",
            "Legacy V1 artifact; geographic holdout AUC 0.42.",
        ),
        "models/profitability_model.pkl": (
            "Profitability Classifier (V1 Legacy)",
            False,
            False,
            "Disabled",
            "Retrospective existing-firm profit",
            "Disabled for startup inference.",
        ),
        "models/improved_profitability_model.pkl": (
            "Improved Profitability Classifier (V1 Legacy)",
            False,
            False,
            "Disabled",
            "Retrospective existing-firm profit",
            "Disabled for startup inference.",
        ),
        "models/v4/logit-4.0.joblib": (
            "LogisticRegression (V4)",
            False,
            False,
            "Research only",
            "ISBS n7 profit vs loss/even (n=1,515)",
            "Random ROC-AUC 0.882; held-out city pooled ROC-AUC 0.233. Research only.",
        ),
        "models/v4/tree-4.0.joblib": (
            "DecisionTreeClassifier (V4)",
            False,
            False,
            "Research only",
            "ISBS n7 profit vs loss/even (n=1,515)",
            "Random ROC-AUC 0.873; held-out city pooled ROC-AUC 0.331. Research only.",
        ),
        "models/v4/forest-4.0.joblib": (
            "RandomForestClassifier (V4)",
            False,
            False,
            "Research only",
            "ISBS n7 profit vs loss/even (n=1,515)",
            "Random ROC-AUC 0.918; held-out city pooled ROC-AUC 0.237. Research only.",
        ),
        "models/v4/extra-4.0.joblib": (
            "ExtraTreesClassifier (V4)",
            False,
            False,
            "Research only",
            "ISBS n7 profit vs loss/even (n=1,515)",
            "Random ROC-AUC 0.910; held-out city pooled ROC-AUC 0.217. Research only.",
        ),
        "models/v4/boost-4.0.joblib": (
            "XGBClassifier (V4)",
            False,
            False,
            "Research only",
            "ISBS n7 profit vs loss/even (n=1,515)",
            "Random ROC-AUC 0.918; held-out city pooled ROC-AUC 0.420. Research only.",
        ),
        "models/v4/calibrated-4.0.joblib": (
            "CalibratedClassifierCV (V4)",
            False,
            False,
            "Research only",
            "ISBS n7 calibrated probabilities",
            "Calibrated on 4-city existing firms; invalid for startup launches.",
        ),
        "models/v4/tuned-4.0.joblib": (
            "Tuned Logistic/Pipeline (V4)",
            False,
            False,
            "Research only",
            "ISBS n7 nested-CV tuned",
            "Requires multi-province longitudinal startup outcomes before deployment.",
        ),
        "models/v4/no_city-4.0.joblib": (
            "LogisticRegression without city (V4)",
            False,
            False,
            "Research only",
            "ISBS n7 without location features",
            "Random AUC drops to 0.559 without city, proving geographic confounding.",
        ),
        "models/v4/prior-4.0.joblib": (
            "DummyClassifier prior baseline (V4)",
            False,
            False,
            "Research only",
            "ISBS n7 class prevalence baseline",
            "Reference baseline (AUC 0.500).",
        ),
        "models/v4/growth-LogisticRegression-4.0.joblib": (
            "Temporal Employment Growth Logit (V4)",
            False,
            False,
            "Research only",
            "World Bank panel headcount growth (n=101 holdout)",
            "Temporal ROC-AUC 0.632, zero positive recall at 0.5. Research only.",
        ),
        "models/v4/growth-ExtraTreesClassifier-4.0.joblib": (
            "Temporal Employment Growth ExtraTrees (V4)",
            False,
            False,
            "Research only",
            "World Bank panel headcount growth",
            "Research only; insufficient positive cohort size.",
        ),
        "models/v4/growth-DummyClassifier-4.0.joblib": (
            "Temporal Growth Baseline (V4)",
            False,
            False,
            "Research only",
            "World Bank panel headcount growth",
            "Reference baseline.",
        ),
        "models/v4/KMeans3-4.0.joblib": (
            "KMeans (k=3) Grid Clustering",
            False,
            False,
            "Research only",
            "Unsupervised UTM grid cells",
            "Max internal silhouette 0.197; descriptive exploration only.",
        ),
        "models/v4/KMeans5-4.0.joblib": (
            "KMeans (k=5) Grid Clustering",
            False,
            False,
            "Research only",
            "Unsupervised UTM grid cells",
            "Descriptive exploration only.",
        ),
        "models/v4/KMeans7-4.0.joblib": (
            "KMeans (k=7) Grid Clustering",
            False,
            False,
            "Research only",
            "Unsupervised UTM grid cells",
            "Descriptive exploration only.",
        ),
        "models/v4/AgglomerativeClustering3-4.0.joblib": (
            "Agglomerative (k=3) Grid Clustering",
            False,
            False,
            "Research only",
            "Unsupervised UTM grid cells",
            "Descriptive exploration only.",
        ),
        "models/v4/AgglomerativeClustering5-4.0.joblib": (
            "Agglomerative (k=5) Grid Clustering",
            False,
            False,
            "Research only",
            "Unsupervised UTM grid cells",
            "Descriptive exploration only.",
        ),
        "models/v4/AgglomerativeClustering7-4.0.joblib": (
            "Agglomerative (k=7) Grid Clustering",
            False,
            False,
            "Research only",
            "Unsupervised UTM grid cells",
            "Descriptive exploration only.",
        ),
        "models/v4/activity-retrieval-4.0.joblib": (
            "TF-IDF Activity Retrieval (V4)",
            False,
            False,
            "Research only",
            "Activity similarity retrieval",
            "Superseded by V6.6 hierarchical CSIC + E5 pipeline.",
        ),
        "models/v5/e5/model.safetensors": (
            "intfloat/multilingual-e5-small (384-dim)",
            True,
            True,
            "Operational",
            "Multilingual Khmer/English dense retrieval & semantic candidate matching",
            "Loaded lazily on CPU for live hybrid RAG search and offline semantic candidate generation.",
        ),
    }

    for rel, (algo, loaded_live, used_live, status, target, notes) in catalog_specs.items():
        path = ROOT / rel
        exists = path.exists()
        entries.append(
            {
                "artifact": rel,
                "algorithm": algo,
                "file_exists": exists,
                "size_bytes": path.stat().st_size if exists else 0,
                "loaded_in_live_app": loaded_live and exists,
                "used_in_live_requests": used_live and exists,
                "status": status if exists else "Missing dependency",
                "target_or_task": target,
                "recommendation_engine_role": (
                    "Semantic retrieval / activity candidate support"
                    if loaded_live
                    else "Not used in live recommendations (V6.6 ranking uses deterministic multi-factor rules)"
                ),
                "required_data_for_deployment": (
                    "None — already operational for retrieval"
                    if loaded_live
                    else "Multi-province longitudinal startup outcome labels (12–24m survival, verified costs, revenue) across all 25 jurisdictions"
                ),
                "notes": notes,
            }
        )

    return entries


def _process_memory_mb() -> float | None:
    try:
        import psutil

        return round(psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024), 2)
    except Exception:
        try:
            import ctypes
            from ctypes import wintypes

            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            pmc = PROCESS_MEMORY_COUNTERS()
            pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
            handle = ctypes.windll.kernel32.GetCurrentProcess()
            if ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
                return round(pmc.WorkingSetSize / (1024 * 1024), 2)
        except Exception:
            return None
    return None


def system_status(include_sensitive: bool = False) -> dict:
    """Return honest live runtime diagnostics with strict status labels and sensitive-field gating."""
    t0 = time.perf_counter()
    ollama = ollama_status(timeout=1.5)
    rag = rag_component_audit()
    fin = financial_evidence_audit()
    cls = coverage_summary()
    models = audit_all_models()

    # Verify SQLite directory database responsiveness
    db_status = "Operational"
    db_counts = {}
    try:
        db_path = ROOT / "datasets/v4/directory.sqlite"
        with sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True) as conn:
            db_counts["moc_companies"] = conn.execute(
                "SELECT COUNT(*) FROM businesses WHERE source='MoC'"
            ).fetchone()[0]
            db_counts["osm_mapped"] = conn.execute(
                "SELECT COUNT(*) FROM businesses WHERE source='OSM'"
            ).fetchone()[0]
            db_counts["activity_rows"] = conn.execute(
                "SELECT COUNT(*) FROM activities"
            ).fetchone()[0]
    except Exception:
        db_status = "Unavailable"

    live_models = [m["algorithm"] for m in models if m["used_in_live_requests"]]
    research_models = [m["algorithm"] for m in models if m["status"] == "Research only"]
    disabled_models = [m["algorithm"] for m in models if m["status"] == "Disabled"]

    components = [
        {
            "component": "FastAPI AI Microservice",
            "status": "Operational",
            "detail": "V6.6 router active alongside backward-compatible V1–V6.5 routes.",
        },
        {
            "component": "Recommendation Engine (V6.6)",
            "status": "Simulated",
            "detail": "Deterministic multi-factor rules over 12 simulated USD templates (not ML success probability).",
        },
        {
            "component": "Financial Validator & Universal Simulator",
            "status": "Operational",
            "detail": "Deterministic Decimal engine covering all 115 categories via user assumptions.",
        },
        {
            "component": "SQLite Business Directory (MoC + OSM)",
            "status": db_status,
            "detail": f"{db_counts.get('moc_companies', 0):,} MoC registrations + {db_counts.get('osm_mapped', 0):,} OSM mapped records (strictly separate).",
        },
        {
            "component": "Local LLM (Ollama)",
            "status": "Operational" if ollama["online"] and ollama["baseline_installed"] else ("Degraded" if ollama["online"] else "Unavailable"),
            "detail": (
                f"Online with {ollama['baseline_model']} (installed: {', '.join(ollama['installed_models'])})."
                if ollama["online"]
                else "Ollama offline — deterministic fallback active."
            ),
        },
        {
            "component": "Hybrid RAG & Embeddings (E5-small + BM25)",
            "status": "Operational" if rag["hybrid_and_rerank_operational"] else "Degraded",
            "detail": f"{rag['knowledge_chunks']} chunks indexed ({rag['embedding_model']}, {rag['embedding_dimensions']}-dim).",
        },
        {
            "component": "Tabular ML Profitability Classifiers",
            "status": "Research only",
            "detail": f"{len(research_models)} research-only models; {len(disabled_models)} legacy disabled models.",
        },
        {
            "component": "Startup Profitability Prediction",
            "status": "Disabled",
            "detail": "Intentionally disabled due to failed geographic generalization (pooled LOCO AUC 0.246).",
        },
        {
            "component": "Verified Startup Cost Dataset",
            "status": "Unavailable",
            "detail": f"0 verified startup templates; 12 simulated templates; 103 categories require user assumptions; {fin['isbs_interviews_with_monetary_amounts']:,} ISBS existing-firm operating interviews.",
        },
        {
            "component": "PostgreSQL / PostGIS Production Migration",
            "status": "Unavailable",
            "detail": "Schema draft ready for Spring Boot / PostgreSQL target; local research runs on SQLite.",
        },
    ]

    result = {
        "application_version": "6.6.0",
        "active_recommendation_engine": "SmartRobor V6.6 Multi-Factor Deterministic Engine",
        "scoring_paradigm": "deterministic_multifactor_rules",
        "fastapi_status": "Operational",
        "ollama": {
            "status": "Operational" if ollama["online"] else "Unavailable",
            "active_llm": ollama["baseline_model"] if ollama["baseline_installed"] else None,
            "installed_models": ollama["installed_models"],
        },
        "rag": {
            "status": "Operational" if rag["hybrid_and_rerank_operational"] else "Degraded",
            "embedding_model": rag["embedding_model"],
            "knowledge_chunks": rag["knowledge_chunks"],
            "checksum_verified": rag["checksum_verified"],
        },
        "database": {
            "status": db_status,
            "engine": "SQLite (local research)",
            "counts": db_counts,
        },
        "ml_models": {
            "live_operational": live_models,
            "live_count": len(live_models),
            "research_only_count": len(research_models),
            "disabled_count": len(disabled_models),
            "disabled_prediction_features": [
                "startup_profitability_prediction",
                "success_probability_forecast",
                "automated_gps_fabrication_for_moc",
                "unreviewed_semantic_category_promotion",
            ],
        },
        "dataset_version": "V6.6 (MoC 30,874 + OSM 18,134 + ISBS 2024 1,759 + Census 2022)",
        "financial_evidence_coverage": {
            "total_categories": fin["total_taxonomy_categories"],
            "verified_startup_templates": fin["verified_startup_templates"],
            "simulated_startup_templates": fin["simulated_startup_templates"],
            "missing_startup_templates": fin["categories_without_startup_costs"],
            "isbs_operating_interviews": fin["isbs_interviews_with_monetary_amounts"],
        },
        "classification_coverage": {
            "before_v6_5_record_pct": cls["before_v6_5"]["suggested_record_pct"],
            "after_v6_6_deterministic_record_pct": cls["after_v6_6"]["deterministic_record_pct"],
            "verified_codes": cls["after_v6_6"]["verified_codes"],
            "pending_review_codes": cls["after_v6_6"]["pending_review_codes"],
        },
        "diagnostics_latency_ms": round((time.perf_counter() - t0) * 1000, 2),
        "components": components,
    }

    if include_sensitive:
        result["runtime_sensitive"] = {
            "pid": os.getpid(),
            "memory_rss_mb": _process_memory_mb(),
            "ollama_host": ollama["host"],
            "ollama_running_models": ollama["running_models"],
            "research_token_configured": len(os.getenv("SMARTROBOR_RESEARCH_TOKEN", "")) >= 32,
        }
    return result
