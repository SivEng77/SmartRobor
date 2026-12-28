"""Phase 8: Comprehensive Machine Learning Research Audit, Valid-Label Benchmarks & Annotation Workflow.

Rules:
- Audits every existing serialized ML model artifact in models/ with algorithm, dataset, target,
  features, validation method, results, deployment status, and reason for use/exclusion.
- Keeps startup profitability prediction DISABLED (never trained on fabricated labels).
- Evaluates only tasks with valid, leakage-free labels (MoC Activity Sector Classification via
  5-Fold GroupKFold by activity_code, and Bilingual Semantic Similarity retrieval).
- Provides a structured human annotation schema & workflow for collecting real relevance and
  entity-matching ground-truth labels rather than inventing synthetic ML accuracy claims.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from src.v6_6.diagnostics import audit_all_models
from src.v7_2.ml_audit import diagnose_isbs_loco_failure, evaluate_valid_ml_tasks


def build_v73_model_inventory(out_csv: Path | None = None) -> list[dict[str, Any]]:
    """Produce complete Phase 8 ML model inventory covering every artifact in models/."""
    raw = audit_all_models()
    rows: list[dict[str, Any]] = []
    for item in raw:
        name = item["artifact"]
        low = name.casefold()
        if "e5" in low:
            algo = "Multilingual E5-Small Transformer (384-dim)"
            ds = "Pretrained intfloat/multilingual-e5-small"
            target = "Dense bilingual semantic embeddings"
            feats = "Khmer & English query/document text"
            val_m = "Hybrid RAG Recall@5 / MRR / NDCG@5"
            res = "Operational in V5–V7.3 Hybrid RAG"
            reason = "Active: provides bilingual semantic retrieval alongside BM25"
        elif "ollama" in low or "qwen" in low:
            algo = "Qwen3 4B Q4_K_M Local LLM"
            ds = "Pretrained Qwen3 4B"
            target = "Structured EN/KM language synthesis"
            feats = "Grounded tool summaries + schema constraints"
            val_m = "Structured EN/KM live inference + Phase 10 self-checker"
            res = "Operational on GTX 1660 Ti (c=1 serial, ~1.2–4.0s)"
            reason = "Active optional language synthesizer; never computes financial math"
        elif "profit" in low or "v2" in low or "xgb" in low or "rf" in low or "lr" in low or "tree" in low:
            algo = item.get("model_type") or "Supervised Classifier (ISBS)"
            ds = "datasets/v2/analytic.csv (ISBS 2024, 4 cities)"
            target = "Binary operating surplus proxy (existing informal firms)"
            feats = "Survey operating covariates (post-launch)"
            val_m = "Leave-One-City-Out (LOCO) CV on deduplicated n=1,237"
            res = "LOCO pooled ROC-AUC 0.307–0.441 (City 3=8.8% vs City 4=95.5%)"
            reason = "EXCLUDED / DISABLED: geographic base-rate confounding & post-launch target leakage"
        elif "cluster" in low or "kmeans" in low:
            algo = "Spatial / Business Clustering"
            ds = "OSM Cambodia mapped POI UTM cells"
            target = "Unsupervised geographic density clusters"
            feats = "UTM coordinates & mapped category counts"
            val_m = "Silhouette / descriptive urban-rural inspection"
            res = "Research-only descriptive clustering"
            reason = "Research-only: OSM volunteer bias prevents demand inference"
        else:
            algo = item.get("model_type") or "Research Artifact"
            ds = "Historical project experiment"
            target = "Exploratory research target"
            feats = "Legacy feature set"
            val_m = "Offline audit"
            res = item.get("status", "Research only")
            reason = item.get("reason") or "Retained for thesis reproducibility; not used in live scoring"

        rows.append({
            "model_name": name,
            "algorithm": algo,
            "training_dataset": ds,
            "training_target": target,
            "training_features": feats,
            "required_inference_inputs": feats,
            "validation_method": val_m,
            "evaluation_results": res,
            "current_deployment_status": item.get("status", "Research only"),
            "used_in_live_requests": bool(item.get("used_in_live_requests", False)),
            "reason_for_use_or_exclusion": reason,
        })

    if out_csv is not None and rows:
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        with out_csv.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    return rows


def get_annotation_workflow_spec() -> dict[str, Any]:
    """Document the required human data collection & annotation workflow before enabling new ML tasks."""
    return {
        "profitability_prediction_enabled": False,
        "why_human_labels_required": (
            "Synthetic user preferences cannot prove real-world recommendation accuracy, and historical ISBS "
            "operating surplus proxies suffer severe 4-city confounding. Independent consented labels are required."
        ),
        "workflows": [
            {
                "task": "MoC <-> OSM Entity Matching (166 pending candidates)",
                "endpoint": "GET /api/v7_3/data/entity-matches & POST /api/v4/matches/review",
                "required_annotators": "2 independent Cambodian researchers + adjudication",
                "target_metric": "Inter-annotator Cohen's kappa >= 0.80",
            },
            {
                "task": "MoC Activity Category Classification (265 pending review codes)",
                "endpoint": "GET /api/v6_6/categories/classification & POST /api/v6_6/categories/classification/review",
                "required_annotators": "Domain reviewer using official CSIC/ISIC Rev.4",
                "target_metric": "Held-out GroupKFold Macro-F1",
            },
            {
                "task": "Cambodia Startup Cost Field Survey (0/115 verified templates)",
                "endpoint": "POST /api/v6_5/survey & POST /api/v6_5/admin/survey/review",
                "required_annotators": "Consented Cambodian entrepreneurs across all 25 provinces",
                "target_metric": "Minimum n>=30 verified quotes per category before upgrading SIMULATED -> VERIFIED",
            },
            {
                "task": "Recommendation Relevance & Khmer Fluency Human Grading",
                "endpoint": "Blank Excel forms in reports/v7/ & reports/v7_1/",
                "required_annotators": "Native Khmer business advisors & BIT/Fintech faculty",
                "target_metric": "NDCG@3 on human relevance labels & 5-point Khmer fluency rubric",
            },
        ],
    }


def run_v73_ml_summary() -> dict[str, Any]:
    from src.v7_3 import VERSION

    inv = build_v73_model_inventory()
    isbs = diagnose_isbs_loco_failure()
    moc_cls = evaluate_valid_ml_tasks()
    return {
        "version": VERSION,
        "profitability_prediction_enabled": False,
        "total_artifacts": len(inv),
        "live_operational_models": [r["model_name"] for r in inv if r["used_in_live_requests"]],
        "isbs_loco_audit": isbs,
        "moc_activity_classification_groupkfold": moc_cls,
        "annotation_workflow": get_annotation_workflow_spec(),
    }
