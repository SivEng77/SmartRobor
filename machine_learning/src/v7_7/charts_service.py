"""Academic Visualization Generator (300-DPI PNG + SVG) for SmartRobor AI V7.7.0.

Honesty rule:
- When valid submitted participants == 0 (e.g., REAL mode before human evaluation starts),
  renders ONLY a clean academic empty-state status figure ("Human evaluation has not started.")
  and NEVER generates fake charts purporting to represent human participants.
- When real or isolated TEST/PILOT data exists, generates thesis-grade 300-DPI PNG & SVG figures
  clearly stamped with the analyzed mode (TEST / PILOT / REAL) and exact sample size N.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from src.v7_7 import DEFAULT_CHARTS_DIR
from src.v7_7.statistics_service import compute_study_statistics


def _require_pyplot():
    # Lazy import keeps the lightweight FastAPI Docker runtime free of GUI/plotting dependencies.
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError(
            "Evaluation chart generation requires the optional 'matplotlib' package (install requirements.txt)."
        ) from exc
    return plt


def _save_both(fig: Any, out_dir: Path, stem: str) -> dict[str, str]:
    plt = _require_pyplot()
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / f"{stem}.png"
    svg_path = out_dir / f"{stem}.svg"
    fig.savefig(png_path, dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(svg_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return {"png": str(png_path), "svg": str(svg_path)}


def generate_evaluation_charts(
    *,
    study_mode: str = "REAL",
    output_dir: Path | str | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Generate 300-DPI PNG and SVG figures for a single study_mode without mixing modes."""
    plt = _require_pyplot()
    out_dir = Path(output_dir) if output_dir else (DEFAULT_CHARTS_DIR / study_mode.lower())
    stats = compute_study_statistics(study_mode=study_mode, suppress_small_demographics=True, db_path=db_path)

    if stats["status"] == "NOT_STARTED":
        fig, ax = plt.subplots(figsize=(8.0, 3.6))
        ax.axis("off")
        ax.add_patch(plt.Rectangle((0.02, 0.06), 0.96, 0.88, fill=True, facecolor="#f8fafc", edgecolor="#0f766e", linewidth=1.8))
        ax.text(0.5, 0.62, "SmartRobor AI V7.7.0 — Human Evaluation Status", ha="center", va="center", fontsize=14, fontweight="bold", color="#0f172a")
        ax.text(0.5, 0.44, "Human evaluation has not started.", ha="center", va="center", fontsize=13, fontweight="bold", color="#0f766e")
        ax.text(
            0.5,
            0.25,
            f"Analyzed Mode: {study_mode} | Valid Submitted Participants: N = 0 | No fabricated or synthetic charts generated.",
            ha="center",
            va="center",
            fontsize=9.5,
            color="#475569",
        )
        saved = _save_both(fig, out_dir, "human_evaluation_status_empty")
        return {
            "study_mode": study_mode,
            "status": "NOT_STARTED",
            "message": "Human evaluation has not started.",
            "charts": {"empty_state": saved},
        }

    charts: dict[str, dict[str, str]] = {}
    n_valid = stats["valid_submitted_participants"]

    # 1. Construct Means with 95% CI
    c_stats = stats.get("construct_statistics") or {}
    c_codes = [k for k, v in c_stats.items() if v.get("mean") is not None]
    if c_codes:
        means = [c_stats[k]["mean"] for k in c_codes]
        ci_lo = [max(0.0, c_stats[k]["mean"] - (c_stats[k]["ci_95_low"] or c_stats[k]["mean"])) for k in c_codes]
        ci_hi = [max(0.0, (c_stats[k]["ci_95_high"] or c_stats[k]["mean"]) - c_stats[k]["mean"]) for k in c_codes]
        fig, ax = plt.subplots(figsize=(8.2, 4.6))
        y_pos = np.arange(len(c_codes))
        ax.barh(y_pos, means, xerr=[ci_lo, ci_hi], color="#0f766e", alpha=0.88, capsize=4, edgecolor="#0f172a", linewidth=0.6)
        ax.set_yticks(y_pos)
        ax.set_yticklabels([f"{k} ({c_stats[k]['title_en']})" for k in c_codes], fontsize=9)
        ax.set_xlim(1.0, 5.25)
        ax.axvline(3.0, color="#94a3b8", linestyle="--", linewidth=1.0, label="Neutral (3.0)")
        for idx, m in enumerate(means):
            ax.text(min(5.15, m + 0.08), idx, f"{m:.2f}", va="center", fontsize=8.5, fontweight="bold")
        ax.set_xlabel("Mean Likert Score (1–5, NA Excluded) with 95% CI")
        ax.set_title(f"Construct Evaluation Summary — Mode: {study_mode} (N={n_valid})")
        ax.invert_yaxis()
        ax.grid(axis="x", alpha=0.25)
        charts["construct_means_ci"] = _save_both(fig, out_dir, "construct_means_ci")

    # 2. Task Completion Rates by Scenario
    sc_map = (stats.get("task_usability") or {}).get("by_scenario") or {}
    if sc_map:
        sc_names = list(sc_map.keys())
        rates = [sc_map[k]["completion_rate_pct"] for k in sc_names]
        fig, ax = plt.subplots(figsize=(8.2, 4.2))
        x_pos = np.arange(len(sc_names))
        ax.bar(x_pos, rates, color="#0284c7", edgecolor="#0f172a", linewidth=0.6)
        ax.set_xticks(x_pos)
        ax.set_xticklabels(sc_names, rotation=30, ha="right", fontsize=8.5)
        ax.set_ylim(0, 110)
        ax.set_ylabel("Completion Rate (%)")
        ax.set_title(f"Scenario Task Completion Rates — Mode: {study_mode}")
        for idx, val in enumerate(rates):
            ax.text(idx, val + 2.0, f"{val:.0f}%", ha="center", fontsize=8)
        ax.grid(axis="y", alpha=0.25)
        charts["task_completion_rates"] = _save_both(fig, out_dir, "task_completion_rates")

    # 3. Blinded Expert IR Metrics
    ex = stats.get("expert_ir_evaluation") or {}
    if ex.get("status") == "COMPUTED":
        labels = ["Precision@5", "NDCG@5", "Hit@5", "Pool Recall@5"]
        vals = [
            ex.get("precision_at_5_mean") or 0.0,
            ex.get("ndcg_at_5_mean") or 0.0,
            ex.get("hit_at_5_rate") or 0.0,
            ex.get("pool_recall_at_5_mean") or 0.0,
        ]
        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        ax.bar(labels, vals, color=["#0f766e", "#0284c7", "#16a34a", "#d97706"], edgecolor="#0f172a", linewidth=0.6)
        ax.set_ylim(0, 1.12)
        ax.set_ylabel("Score (0.0 – 1.0)")
        ax.set_title(f"Blinded Expert Recommendation Evaluation — Mode: {study_mode} (Experts={ex.get('n_experts')})")
        for idx, v in enumerate(vals):
            ax.text(idx, v + 0.03, f"{v:.3f}", ha="center", fontsize=9, fontweight="bold")
        ax.grid(axis="y", alpha=0.25)
        charts["expert_ir_metrics"] = _save_both(fig, out_dir, "expert_ir_metrics")

    # 4. Khmer Language Quality Review
    kr = stats.get("khmer_language_review") or {}
    if kr.get("status") == "COMPUTED":
        crit = kr.get("criteria") or {}
        k_codes = [k for k, v in crit.items() if v.get("mean") is not None]
        if k_codes:
            k_means = [crit[k]["mean"] for k in k_codes]
            fig, ax = plt.subplots(figsize=(8.0, 4.4))
            y_pos = np.arange(len(k_codes))
            ax.barh(y_pos, k_means, color="#7c3aed", alpha=0.85, edgecolor="#0f172a", linewidth=0.6)
            ax.set_yticks(y_pos)
            ax.set_yticklabels([f"{k}: {crit[k]['label_en']}" for k in k_codes], fontsize=8.5)
            ax.set_xlim(1.0, 5.25)
            ax.invert_yaxis()
            ax.set_xlabel("Mean Score (1–5)")
            ax.set_title(f"Khmer Language Quality Review — Mode: {study_mode} (Reviews={kr.get('n_reviews')})")
            ax.grid(axis="x", alpha=0.25)
            charts["khmer_language_scores"] = _save_both(fig, out_dir, "khmer_language_scores")

    return {
        "study_mode": study_mode,
        "status": "GENERATED",
        "valid_submitted_participants": n_valid,
        "charts": charts,
    }
