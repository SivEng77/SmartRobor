"""Reproducible Statistical Analysis Engine for SmartRobor AI V7.7.2 Human Evaluation.

Research integrity & missing-data guarantees:
- Strictly separates all 5 response states: ANSWERED, NOT_APPLICABLE, UNANSWERED,
  SKIPPED_BY_PARTICIPANT, NOT_PRESENTED.
- ONLY explicit numerical responses (1..5, response_status='ANSWERED') enter means, medians,
  SDs, IQRs, CIs, Cronbach's alpha, correlations, and nonparametric tests.
- NEVER treats UNANSWERED or NOT_APPLICABLE as 0, and NEVER silently imputes missing answers.
- Enforces documented construct-level minimum answered-item policy (ceil(k/2) answered items)
  before computing a participant's construct score.
- Expert IR preserves explicit 0 (Irrelevant) distinctly from NULL (Unjudged), tracks
  evaluation_coverage_pct, and computes Pool Recall@5 only when judged controls exist.
- Supports admin filters: study_mode, questionnaire_version, participant_group, scenario_code,
  date_from, date_to.
"""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats as sp_stats

from src.v7_7 import QUESTIONNAIRE_VERSION, load_v77_config
from src.v7_7.database import get_active_study, get_connection, init_database, parse_utc
from src.v7_7.privacy import suppress_small_cells
from src.v7_7.questionnaire import (
    KHMER_ISSUE_FLAGS,
    KHMER_REVIEW_CRITERIA,
    QUESTIONNAIRE_SECTIONS,
)


def _round_or_none(val: float | None, ndigits: int = 4) -> float | None:
    if val is None or not math.isfinite(val):
        return None
    return round(float(val), ndigits)


def compute_descriptive_stats(values: list[float], *, seed: int = 42, n_boot: int = 400) -> dict[str, Any]:
    arr = np.asarray([float(x) for x in values if x is not None and math.isfinite(float(x))], dtype=float)
    n = int(arr.size)
    if n == 0:
        return {
            "state": "NOT_APPLICABLE",
            "n": 0,
            "mean": None,
            "median": None,
            "sd": None,
            "q1": None,
            "q3": None,
            "iqr": None,
            "min": None,
            "max": None,
            "ci_95_low": None,
            "ci_95_high": None,
            "ci_method": "NONE",
        }
    mean_v = float(np.mean(arr))
    med_v = float(np.median(arr))
    sd_v = float(np.std(arr, ddof=1)) if n >= 2 else None
    q1, q3 = float(np.percentile(arr, 25)), float(np.percentile(arr, 75))
    iqr_v = q3 - q1

    ci_lo = ci_hi = None
    ci_method = "INSUFFICIENT_DATA"
    if n >= 2:
        if sd_v is not None and sd_v == 0.0:
            ci_lo = ci_hi = mean_v
            ci_method = "ZERO_VARIANCE"
        elif n >= 5:
            rng = np.random.default_rng(seed)
            idx = rng.integers(0, n, size=(n_boot, n))
            boot_means = arr[idx].mean(axis=1)
            ci_lo = float(np.percentile(boot_means, 2.5))
            ci_hi = float(np.percentile(boot_means, 97.5))
            ci_method = "BOOTSTRAP_PERCENTILE_95"
        else:
            se = sd_v / math.sqrt(n)
            t_crit = float(sp_stats.t.ppf(0.975, df=n - 1))
            ci_lo = mean_v - t_crit * se
            ci_hi = mean_v + t_crit * se
            ci_method = "STUDENT_T_95"

    return {
        "state": "AVAILABLE" if n >= 2 else "INSUFFICIENT_DATA",
        "n": n,
        "mean": _round_or_none(mean_v, 4),
        "median": _round_or_none(med_v, 4),
        "sd": _round_or_none(sd_v, 4),
        "q1": _round_or_none(q1, 4),
        "q3": _round_or_none(q3, 4),
        "iqr": _round_or_none(iqr_v, 4),
        "min": _round_or_none(float(np.min(arr)), 4),
        "max": _round_or_none(float(np.max(arr)), 4),
        "ci_95_low": _round_or_none(ci_lo, 4),
        "ci_95_high": _round_or_none(ci_hi, 4),
        "ci_method": ci_method,
    }


def compute_cronbach_alpha(
    matrix: np.ndarray,
    item_codes: list[str],
    *,
    min_n: int = 5,
    seed: int = 42,
    n_boot: int = 400,
) -> dict[str, Any]:
    n, k = matrix.shape if matrix.ndim == 2 else (0, len(item_codes))
    if k < 2:
        return {
            "status": "NOT_APPLICABLE",
            "state": "NOT_APPLICABLE",
            "n_complete": int(n),
            "k_items": int(k),
            "alpha": None,
            "ci_95_low": None,
            "ci_95_high": None,
            "item_diagnostics": [],
        }
    if n < min_n:
        return {
            "status": "INSUFFICIENT_DATA",
            "state": "INSUFFICIENT_DATA",
            "reason": f"Requires at least {min_n} complete cases per construct (observed n={n}).",
            "n_complete": int(n),
            "k_items": int(k),
            "alpha": None,
            "ci_95_low": None,
            "ci_95_high": None,
            "item_diagnostics": [],
        }

    def _alpha_raw(m: np.ndarray) -> float | None:
        item_vars = np.var(m, axis=0, ddof=1)
        total_var = float(np.var(m.sum(axis=1), ddof=1))
        if total_var <= 1e-12:
            return None
        kk = m.shape[1]
        return float((kk / (kk - 1.0)) * (1.0 - float(item_vars.sum()) / total_var))

    alpha_val = _alpha_raw(matrix)
    if alpha_val is None:
        return {
            "status": "INSUFFICIENT_DATA",
            "state": "INSUFFICIENT_DATA",
            "reason": "Zero total construct variance (identical ratings); Cronbach's alpha is undefined.",
            "n_complete": int(n),
            "k_items": int(k),
            "alpha": None,
            "ci_95_low": None,
            "ci_95_high": None,
            "item_diagnostics": [],
        }

    rng = np.random.default_rng(seed)
    boot_alphas: list[float] = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        a_b = _alpha_raw(matrix[idx, :])
        if a_b is not None and math.isfinite(a_b):
            boot_alphas.append(a_b)
    ci_lo = float(np.percentile(boot_alphas, 2.5)) if len(boot_alphas) >= 20 else None
    ci_hi = float(np.percentile(boot_alphas, 97.5)) if len(boot_alphas) >= 20 else None

    item_diagnostics = []
    totals = matrix.sum(axis=1)
    for j, code in enumerate(item_codes):
        col = matrix[:, j]
        rest = totals - col
        if np.std(col, ddof=1) > 1e-12 and np.std(rest, ddof=1) > 1e-12:
            citc = float(np.corrcoef(col, rest)[0, 1])
        else:
            citc = None
        if k >= 3:
            sub = np.delete(matrix, j, axis=1)
            a_del = _alpha_raw(sub)
        else:
            a_del = None
        item_diagnostics.append(
            {
                "item_code": code,
                "corrected_item_total_r": _round_or_none(citc, 4),
                "alpha_if_deleted": _round_or_none(a_del, 4),
            }
        )

    return {
        "status": "COMPUTED",
        "state": "AVAILABLE",
        "n_complete": int(n),
        "k_items": int(k),
        "alpha": _round_or_none(alpha_val, 4),
        "ci_95_low": _round_or_none(ci_lo, 4),
        "ci_95_high": _round_or_none(ci_hi, 4),
        "item_diagnostics": item_diagnostics,
    }


def compute_ndcg_at_k(ranked_relevances: list[int], all_pool_relevances: list[int], k: int = 5) -> float | None:
    if not all_pool_relevances:
        return None
    ideal = sorted([int(r) for r in all_pool_relevances], reverse=True)[:k]
    idcg = sum((2 ** rel - 1) / math.log2(idx + 1) for idx, rel in enumerate(ideal, start=1))
    if idcg <= 0.0:
        return 0.0
    dcg = sum((2 ** int(rel) - 1) / math.log2(idx + 1) for idx, rel in enumerate(ranked_relevances[:k], start=1))
    return float(dcg / idcg)


def compute_quadratic_weighted_kappa(r1: list[int], r2: list[int], min_rating: int = 0, max_rating: int = 3) -> float | None:
    if len(r1) != len(r2) or len(r1) < 2:
        return None
    n_cat = max_rating - min_rating + 1
    O = np.zeros((n_cat, n_cat), dtype=float)
    for a, b in zip(r1, r2):
        ia, ib = int(a) - min_rating, int(b) - min_rating
        if 0 <= ia < n_cat and 0 <= ib < n_cat:
            O[ia, ib] += 1.0
    total = O.sum()
    if total <= 0:
        return None
    W = np.zeros((n_cat, n_cat), dtype=float)
    for i in range(n_cat):
        for j in range(n_cat):
            W[i, j] = ((i - j) ** 2) / ((n_cat - 1) ** 2)
    hist_a = O.sum(axis=1)
    hist_b = O.sum(axis=0)
    E = np.outer(hist_a, hist_b) / total
    denom = float((W * E).sum())
    if denom <= 1e-12:
        return 1.0 if float((W * O).sum()) <= 1e-12 else None
    return float(1.0 - (W * O).sum() / denom)


def compute_krippendorff_alpha_interval(units_ratings: list[list[float]]) -> float | None:
    valid_units = [u for u in units_ratings if len(u) >= 2]
    if len(valid_units) < 2:
        return None
    all_vals: list[float] = []
    do_num = 0.0
    n_total = 0
    for u in valid_units:
        m = len(u)
        n_total += m
        all_vals.extend(u)
        for i in range(m):
            for j in range(m):
                if i != j:
                    do_num += ((u[i] - u[j]) ** 2) / (m - 1)
    do = do_num / n_total
    arr = np.asarray(all_vals, dtype=float)
    de_num = 0.0
    for i in range(len(arr)):
        de_num += float(np.sum((arr[i] - arr) ** 2))
    de = de_num / (n_total * (n_total - 1)) if n_total > 1 else 0.0
    if de <= 1e-12:
        return 1.0 if do <= 1e-12 else None
    return float(1.0 - do / de)


def get_mode_counts(db_path: Path | str | None = None) -> dict[str, dict[str, int]]:
    init_database(db_path)
    out: dict[str, dict[str, int]] = {}
    with get_connection(db_path) as conn:
        for mode in ("TEST", "PILOT", "REAL"):
            part_rows = conn.execute(
                "SELECT status, COUNT(*) AS c FROM evaluation_participants WHERE study_mode = ? GROUP BY status",
                (mode,),
            ).fetchall()
            counts = {r["status"]: int(r["c"]) for r in part_rows}
            cons_acc = conn.execute(
                "SELECT COUNT(*) AS c FROM evaluation_consents WHERE study_mode = ? AND decision = 'ACCEPT'",
                (mode,),
            ).fetchone()["c"]
            cons_dec = conn.execute(
                "SELECT COUNT(*) AS c FROM evaluation_consents WHERE study_mode = ? AND decision = 'DECLINE'",
                (mode,),
            ).fetchone()["c"]
            started_s = conn.execute(
                "SELECT COUNT(*) AS c FROM evaluation_sessions WHERE study_mode = ?",
                (mode,),
            ).fetchone()["c"]
            out[mode] = {
                "total_participants": sum(counts.values()),
                "started_evaluations": int(started_s),
                "active_in_progress": counts.get("ACTIVE", 0),
                "submitted": counts.get("SUBMITTED", 0),
                "declined": counts.get("DECLINED", 0),
                "withdrawn": counts.get("WITHDRAWN", 0),
                "consents_accepted": int(cons_acc),
                "consents_declined": int(cons_dec),
            }
    return out


def compute_study_statistics(
    *,
    study_mode: str = "REAL",
    suppress_small_demographics: bool = True,
    questionnaire_version: str | None = None,
    participant_group: str | None = None,
    scenario_code: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    if study_mode not in ("TEST", "PILOT", "REAL"):
        raise ValueError("study_mode must be TEST, PILOT, or REAL.")
    study = get_active_study(db_path)
    cfg = load_v77_config()
    k_thresh = int(cfg.get("small_cell_suppression_threshold", 5))
    mode_counts = get_mode_counts(db_path)

    with get_connection(db_path) as conn:
        p_sql = """
            SELECT p.*, s.session_id, s.started_at, s.submitted_at, s.device_class,
                   s.questionnaire_version, s.assigned_scenarios_json
            FROM evaluation_participants p
            JOIN evaluation_sessions s ON s.participant_id = p.participant_id
            WHERE p.study_mode = ? AND p.status = 'SUBMITTED' AND s.status = 'SUBMITTED'
        """
        p_params: list[Any] = [study_mode]
        if questionnaire_version:
            p_sql += " AND s.questionnaire_version = ?"
            p_params.append(questionnaire_version)
        if participant_group:
            p_sql += " AND p.participant_group = ?"
            p_params.append(participant_group)
        if date_from:
            p_sql += " AND substr(s.submitted_at, 1, 10) >= ?"
            p_params.append(date_from[:10])
        if date_to:
            p_sql += " AND substr(s.submitted_at, 1, 10) <= ?"
            p_params.append(date_to[:10])
        p_sql += " ORDER BY s.submitted_at ASC"

        valid_parts = conn.execute(p_sql, p_params).fetchall()
        if scenario_code:
            valid_parts = [
                r for r in valid_parts
                if scenario_code in json.loads(r["assigned_scenarios_json"] or "[]")
            ]

        valid_part_ids = [r["participant_id"] for r in valid_parts]
        valid_sessions = {r["session_id"] for r in valid_parts}
        n_valid = len(valid_part_ids)

        # Specialists can submit independent reviews without a questionnaire.
        # Use the activity date until the session has a submission date.
        def filtered_activity(query: str):
            return conn.execute(
                """
                SELECT a.* FROM (
                """ + query + """
                ) a
                JOIN evaluation_sessions s ON s.session_id = a.session_id
                JOIN evaluation_participants p ON p.participant_id = s.participant_id
                WHERE a.study_mode = :mode AND p.status != 'WITHDRAWN'
                  AND (:version IS NULL OR s.questionnaire_version = :version)
                  AND (:group_name IS NULL OR p.participant_group = :group_name)
                  AND (:scenario IS NULL OR a.scenario_code = :scenario)
                  AND (:start IS NULL OR substr(coalesce(s.submitted_at, a.activity_at), 1, 10) >= :start)
                  AND (:end IS NULL OR substr(coalesce(s.submitted_at, a.activity_at), 1, 10) <= :end)
                """,
                {
                    "mode": study_mode,
                    "version": questionnaire_version or None,
                    "group_name": participant_group or None,
                    "scenario": scenario_code or None,
                    "start": date_from[:10] if date_from else None,
                    "end": date_to[:10] if date_to else None,
                },
            ).fetchall()

        expert_rows = filtered_activity(
            "SELECT *, recorded_at AS activity_at FROM recommendation_judgments WHERE judgment_kind = 'expert_blind'"
        )
        khmer_rows = filtered_activity(
            "SELECT *, recorded_at AS activity_at FROM conversation_judgments WHERE judgment_kind = 'khmer_review'"
        )
        task_rows = filtered_activity(
            "SELECT *, coalesce(completed_at, started_at) AS activity_at FROM evaluation_task_attempts"
        )

        conv_p_rows = [
            r for r in conn.execute(
                """
                SELECT c.*
                FROM conversation_judgments c
                JOIN evaluation_participants p ON p.participant_id = c.participant_id
                WHERE c.study_mode = ? AND c.judgment_kind = 'participant' AND p.status = 'SUBMITTED'
                """,
                (study_mode,),
            ).fetchall()
            if r["session_id"] in valid_sessions and (not scenario_code or r["scenario_code"] == scenario_code)
        ]

        q_rows = [
            r for r in conn.execute(
                """
                SELECT q.*
                FROM questionnaire_responses q
                JOIN evaluation_participants p ON p.participant_id = q.participant_id
                WHERE q.study_mode = ? AND p.status = 'SUBMITTED'
                """,
                (study_mode,),
            ).fetchall()
            if r["session_id"] in valid_sessions
        ]

        rec_p_rows = [
            r for r in conn.execute(
                """
                SELECT r.*
                FROM recommendation_judgments r
                JOIN evaluation_participants p ON p.participant_id = r.participant_id
                WHERE r.study_mode = ? AND r.judgment_kind = 'participant' AND p.status = 'SUBMITTED'
                """,
                (study_mode,),
            ).fetchall()
            if r["session_id"] in valid_sessions and (not scenario_code or r["scenario_code"] == scenario_code)
        ]

        fin_rows = [
            r for r in conn.execute(
                """
                SELECT f.*
                FROM financial_judgments f
                JOIN evaluation_participants p ON p.participant_id = f.participant_id
                WHERE f.study_mode = ? AND p.status = 'SUBMITTED'
                """,
                (study_mode,),
            ).fetchall()
            if r["session_id"] in valid_sessions and (not scenario_code or r["scenario_code"] == scenario_code)
        ]

        fb_count = sum(
            row["n"] for row in conn.execute(
                "SELECT session_id, COUNT(*) AS n FROM participant_feedback WHERE study_mode = ? GROUP BY session_id",
                (study_mode,),
            )
            if row["session_id"] in valid_sessions
        )

    methodological_notes = {
        "missing_data_policy": (
            "Strict 5-state separation: ANSWERED (1-5 numeric), NOT_APPLICABLE, UNANSWERED, "
            "SKIPPED_BY_PARTICIPANT, NOT_PRESENTED. Only ANSWERED numeric values enter means, SDs, "
            "medians, IQRs, and reliability metrics. No silent imputation and no zero-substitution."
        ),
        "construct_minimum_items_policy": (
            "A participant's construct mean is computed only when at least ceil(k/2) items in that "
            "construct have valid numerical answers (minimum 2 items)."
        ),
        "financial_separation_policy": (
            "A. Mathematical correctness (deterministic Decimal engine) is strictly separate from "
            "B. Participant understanding, C. Participant perceived usefulness, and D. Expert plausibility."
        ),
        "task_completion_vs_correctness": (
            "Task completion rate measures logged scenario completion only, distinct from objective algorithmic correctness."
        ),
    }

    applied_filters = {
        "study_mode": study_mode,
        "questionnaire_version": questionnaire_version,
        "participant_group": participant_group,
        "scenario_code": scenario_code,
        "date_from": date_from,
        "date_to": date_to,
    }

    if n_valid == 0 and len(expert_rows) == 0 and len(khmer_rows) == 0:
        return {
            "study_id": study["study_id"],
            "active_study_mode": study["active_mode"],
            "analyzed_mode": study_mode,
            "applied_filters": applied_filters,
            "questionnaire_version_current": QUESTIONNAIRE_VERSION,
            "questionnaire_versions_observed": {},
            "mixed_questionnaire_versions": False,
            "status": "NOT_STARTED",
            "statistical_state": "NOT_STARTED",
            "message": "Human evaluation has not started.",
            "message_km": "ការវាយតម្លៃដោយអ្នកចូលរួមជាក់ស្តែងមិនទាន់បានចាប់ផ្តើមនៅឡើយទេ។",
            "valid_submitted_participants": 0,
            "average_completion_duration_sec": None,
            "data_collection_period": {"first_submission_utc": None, "last_submission_utc": None},
            "response_status_totals": {
                "ANSWERED": 0,
                "NOT_APPLICABLE": 0,
                "UNANSWERED": 0,
                "SKIPPED_BY_PARTICIPANT": 0,
                "NOT_PRESENTED": 0,
                "valid_numerical_ratings": 0,
                "explicit_not_applicable": 0,
                "unanswered": 0,
                "skipped_by_participant": 0,
                "not_presented": 0,
                "overall_valid_completion_pct": None,
            },
            "mode_counts": mode_counts,
            "recruitment_progress": {
                "targets": study["recruitment_plan"]["targets"],
                "total_target": study["recruitment_plan"]["total_target"],
                "actual_submitted": 0,
                "completion_pct": 0.0,
            },
            "demographics": {},
            "task_usability": {"state": "NOT_STARTED", "total_attempts": 0, "by_scenario": {}},
            "item_statistics": {},
            "construct_statistics": {},
            "reliability_cronbach_alpha": {},
            "exploratory_correlations": {"status": "NOT_STARTED", "state": "NOT_STARTED", "pairs": []},
            "nonparametric_group_comparisons": {"status": "NOT_STARTED", "state": "NOT_STARTED", "constructs": {}},
            "expert_ir_evaluation": {"status": "NOT_EVALUATED", "state": "NOT_EVALUATED", "n_experts": 0},
            "khmer_language_review": {"status": "NOT_EVALUATED", "state": "NOT_EVALUATED", "n_reviews": 0},
            "participant_judgments": {"recommendation_count": 0, "financial_count": 0, "conversation_count": 0, "feedback_count": 0},
            "methodological_notes": methodological_notes,
        }

    durations: list[float] = []
    submitted_ts: list[str] = []
    q_versions = Counter()
    for r in valid_parts:
        q_versions[r["questionnaire_version"] or QUESTIONNAIRE_VERSION] += 1
        if r["submitted_at"]:
            submitted_ts.append(r["submitted_at"])
        t0, t1 = parse_utc(r["started_at"]), parse_utc(r["submitted_at"])
        if t0 and t1:
            durations.append(max(0.0, (t1 - t0).total_seconds()))
    avg_dur = round(float(np.mean(durations)), 2) if durations else None

    def _group_counts(field: str) -> dict[str, Any]:
        raw = dict(Counter(r[field] for r in valid_parts))
        if suppress_small_demographics:
            return suppress_small_cells(raw, threshold=k_thresh)
        return {"counts": raw, "suppression_threshold": 0, "suppressed_categories": [], "has_suppressed_cells": False}

    demographics = {
        "participant_group": _group_counts("participant_group"),
        "age_group": _group_counts("age_group"),
        "province_group": _group_counts("province_group"),
        "education_level": _group_counts("education_level"),
        "business_experience": _group_counts("business_experience"),
        "ai_familiarity": _group_counts("ai_familiarity"),
        "preferred_language": _group_counts("preferred_language"),
    }

    by_sc: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for t in task_rows:
        by_sc[t["scenario_code"]].append(dict(t))
    scenario_stats = {}
    for sc, rows in sorted(by_sc.items()):
        outcomes = Counter(r["outcome"] for r in rows)
        understood = Counter(r["system_understood_input"] for r in rows)
        completed_n = outcomes.get("completed", 0) + outcomes.get("completed_with_difficulty", 0)
        times = [r["completion_time_sec"] for r in rows if r["completion_time_sec"] is not None]
        scenario_stats[sc] = {
            "attempts": len(rows),
            "outcomes": dict(outcomes),
            "perceived_ai_understanding": dict(understood),
            "completion_rate_pct": round(100.0 * completed_n / len(rows), 2) if rows else 0.0,
            "assistance_requested_count": sum(int(r["assistance_requested"]) for r in rows),
            "total_errors": sum(int(r["error_count"]) for r in rows),
            "time_sec_stats": compute_descriptive_stats(times),
        }

    # Exact 5-state mapping per participant & item
    by_participant_val: dict[str, dict[str, int | None]] = defaultdict(dict)
    by_participant_status: dict[str, dict[str, str]] = defaultdict(dict)
    by_item_values: dict[str, list[int]] = defaultdict(list)
    by_item_status_counts: dict[str, Counter] = defaultdict(Counter)
    by_item_freq: dict[str, Counter] = defaultdict(Counter)

    for qr in q_rows:
        ic = qr["item_code"]
        pid = qr["participant_id"]
        st = qr["response_status"] if "response_status" in qr.keys() and qr["response_status"] else (
            "ANSWERED" if qr["numeric_value"] is not None else ("NOT_APPLICABLE" if int(qr["is_na"]) == 1 else "UNANSWERED")
        )
        by_participant_status[pid][ic] = st
        by_item_status_counts[ic][st] += 1
        if st == "ANSWERED" and qr["numeric_value"] is not None:
            val = int(qr["numeric_value"])
            by_participant_val[pid][ic] = val
            by_item_values[ic].append(val)
            by_item_freq[ic][str(val)] += 1
        else:
            by_participant_val[pid][ic] = None
            by_item_freq[ic][st] += 1

    item_statistics: dict[str, Any] = {}
    construct_statistics: dict[str, Any] = {}
    reliability_alpha: dict[str, Any] = {}
    participant_construct_means: dict[str, dict[str, float]] = defaultdict(dict)

    tot_ans = tot_na = tot_unans = tot_skip = tot_not_pres = 0

    for sec in QUESTIONNAIRE_SECTIONS:
        c_code = sec["construct_code"]
        q_codes = [q["item_code"] for q in sec["questions"]]
        min_req = max(2, (len(q_codes) + 1) // 2)

        for q in sec["questions"]:
            ic = q["item_code"]
            desc = compute_descriptive_stats(by_item_values.get(ic, []))
            scnt = by_item_status_counts[ic]
            n_ans = desc["n"]
            n_na = int(scnt.get("NOT_APPLICABLE", 0))
            n_skip = int(scnt.get("SKIPPED_BY_PARTICIPANT", 0))
            n_not_pres = int(scnt.get("NOT_PRESENTED", 0))
            n_recorded_unans = int(scnt.get("UNANSWERED", 0))
            # Any submitted participant with no row for this item is UNANSWERED (not NA!)
            n_absent = max(0, n_valid - (n_ans + n_na + n_skip + n_not_pres + n_recorded_unans))
            n_unans = n_recorded_unans + n_absent
            n_pres = max(0, n_valid - n_not_pres)

            tot_ans += n_ans
            tot_na += n_na
            tot_unans += n_unans
            tot_skip += n_skip
            tot_not_pres += n_not_pres

            freq = {str(v): int(by_item_freq[ic].get(str(v), 0)) for v in range(1, 6)}
            freq["NA"] = n_na
            freq["UNANSWERED"] = n_unans
            freq["SKIPPED_BY_PARTICIPANT"] = n_skip
            freq["NOT_PRESENTED"] = n_not_pres
            pct_valid_of_answered = {
                str(v): round(100.0 * freq[str(v)] / n_ans, 2) if n_ans > 0 else 0.0
                for v in range(1, 6)
            }
            item_statistics[ic] = {
                "construct_code": c_code,
                "section_code": sec["section_code"],
                "text_en": q["text_en"],
                "text_km": q["text_km"],
                "n_presented": n_pres,
                "valid_numeric_n": n_ans,
                "n_answered": n_ans,
                "na_count": n_na,
                "n_not_applicable": n_na,
                "missing_count": n_unans + n_skip,
                "n_unanswered": n_unans,
                "n_skipped": n_skip,
                "n_not_presented": n_not_pres,
                "valid_response_pct": round(100.0 * n_ans / n_pres, 2) if n_pres > 0 else 0.0,
                "missing_response_pct": round(100.0 * (n_unans + n_skip) / n_pres, 2) if n_pres > 0 else 0.0,
                "frequency": freq,
                "percentage_of_valid": pct_valid_of_answered,
                **desc,
            }

        c_means: list[float] = []
        complete_rows: list[list[float]] = []
        below_min_count = 0
        for pid in valid_part_ids:
            vals = [by_participant_val[pid].get(ic) for ic in q_codes]
            numeric_vals = [float(v) for v in vals if v is not None]
            if len(numeric_vals) >= min_req:
                pm = float(np.mean(numeric_vals))
                c_means.append(pm)
                participant_construct_means[pid][c_code] = pm
            else:
                below_min_count += 1
            if len(numeric_vals) == len(q_codes):
                complete_rows.append(numeric_vals)

        construct_statistics[c_code] = {
            "section_code": sec["section_code"],
            "title_en": sec["title_en"],
            "title_km": sec["title_km"],
            "items": q_codes,
            "min_answered_items_required": min_req,
            "missing_or_all_na_participants": below_min_count,
            **compute_descriptive_stats(c_means),
        }

        mat = np.asarray(complete_rows, dtype=float) if complete_rows else np.empty((0, len(q_codes)))
        reliability_alpha[c_code] = compute_cronbach_alpha(mat, q_codes)

    construct_codes = [s["construct_code"] for s in QUESTIONNAIRE_SECTIONS]
    corr_pairs: list[dict[str, Any]] = []
    for i in range(len(construct_codes)):
        for j in range(i + 1, len(construct_codes)):
            c1, c2 = construct_codes[i], construct_codes[j]
            xs, ys = [], []
            for pid in valid_part_ids:
                if c1 in participant_construct_means[pid] and c2 in participant_construct_means[pid]:
                    xs.append(participant_construct_means[pid][c1])
                    ys.append(participant_construct_means[pid][c2])
            if len(xs) >= 5 and np.std(xs) > 1e-12 and np.std(ys) > 1e-12:
                rho, pval = sp_stats.spearmanr(xs, ys)
                corr_pairs.append(
                    {
                        "construct_a": c1,
                        "construct_b": c2,
                        "n": len(xs),
                        "spearman_rho": _round_or_none(float(rho), 4),
                        "p_value": _round_or_none(float(pval), 5),
                    }
                )
    exploratory_correlations = {
        "status": "COMPUTED_EXPLORATORY" if corr_pairs else "INSUFFICIENT_DATA",
        "state": "AVAILABLE" if corr_pairs else "INSUFFICIENT_DATA",
        "method": "Spearman rank correlation (exploratory, unadjusted)",
        "pairs": corr_pairs,
    }

    group_by_pid = {r["participant_id"]: r["participant_group"] for r in valid_parts}
    group_comparisons: dict[str, Any] = {}
    for c_code in construct_codes:
        by_grp: dict[str, list[float]] = defaultdict(list)
        for pid in valid_part_ids:
            if c_code in participant_construct_means[pid]:
                by_grp[group_by_pid[pid]].append(participant_construct_means[pid][c_code])
        eligible_grps = {g: vs for g, vs in by_grp.items() if len(vs) >= 3}
        if len(eligible_grps) >= 2:
            arrays = list(eligible_grps.values())
            all_v = [v for a in arrays for v in a]
            if np.std(all_v) > 1e-12:
                h_stat, p_val = sp_stats.kruskal(*arrays)
                n_all = len(all_v)
                k_grps = len(arrays)
                eps_sq = max(0.0, (float(h_stat) - k_grps + 1.0) / max(1.0, (n_all - k_grps)))
                group_comparisons[c_code] = {
                    "status": "COMPUTED",
                    "state": "AVAILABLE",
                    "test": "Kruskal-Wallis H",
                    "groups_included": {g: len(vs) for g, vs in eligible_grps.items()},
                    "h_statistic": _round_or_none(float(h_stat), 4),
                    "p_value": _round_or_none(float(p_val), 5),
                    "epsilon_squared": _round_or_none(eps_sq, 4),
                }
            else:
                group_comparisons[c_code] = {"status": "INSUFFICIENT_DATA", "state": "INSUFFICIENT_DATA", "reason": "Zero variance across groups."}
        else:
            group_comparisons[c_code] = {
                "status": "INSUFFICIENT_DATA",
                "state": "INSUFFICIENT_DATA",
                "reason": "Requires at least 2 participant groups with n >= 3 each.",
            }

    expert_eval = _compute_expert_ir_summary(expert_rows)
    khmer_eval = _compute_khmer_review_summary(khmer_rows)

    rec_rel = [int(r["relevance_score"]) for r in rec_p_rows if r["relevance_score"] is not None]
    rec_bud = [int(r["budget_fit_rating"]) for r in rec_p_rows if r["budget_fit_rating"] is not None]
    rec_real = [int(r["cambodia_realism_rating"]) for r in rec_p_rows if r["cambodia_realism_rating"] is not None]
    rec_exp = [int(r["explanation_clarity_rating"]) for r in rec_p_rows if r["explanation_clarity_rating"] is not None]

    fin_res = [int(r["budget_reserve_clarity"]) for r in fin_rows if r["budget_reserve_clarity"] is not None]
    fin_cost = [int(r["startup_cost_realism"]) for r in fin_rows if r["startup_cost_realism"] is not None]
    fin_risk = [int(r["risk_warning_clarity"]) for r in fin_rows if r["risk_warning_clarity"] is not None]
    fin_disc_choices = Counter(
        (r["simulated_disclaimer_choice"] or ("yes" if r["simulated_disclaimer_noticed"] == 1 else ("no" if r["simulated_disclaimer_noticed"] == 0 else "unanswered")))
        for r in fin_rows
    )

    conv_nat = [int(r["khmer_naturalness"]) for r in conv_p_rows if r["khmer_naturalness"] is not None]
    conv_clr = [int(r["khmer_clarity"]) for r in conv_p_rows if r["khmer_clarity"] is not None]
    conv_grm = [int(r["khmer_grammar"]) for r in conv_p_rows if r["khmer_grammar"] is not None]
    conv_voc = [int(r["khmer_vocabulary"]) for r in conv_p_rows if r["khmer_vocabulary"] is not None]
    conv_int = [int(r["intent_understanding"]) for r in conv_p_rows if r["intent_understanding"] is not None]

    total_presented_all = tot_ans + tot_na + tot_unans + tot_skip
    overall_valid_pct = round(100.0 * tot_ans / total_presented_all, 2) if total_presented_all > 0 else None
    total_target = int(study["recruitment_plan"].get("total_target") or 60)
    overall_state = "AVAILABLE" if n_valid >= 2 else "INSUFFICIENT_DATA"

    return {
        "study_id": study["study_id"],
        "active_study_mode": study["active_mode"],
        "analyzed_mode": study_mode,
        "applied_filters": applied_filters,
        "questionnaire_version_current": QUESTIONNAIRE_VERSION,
        "questionnaire_versions_observed": dict(q_versions),
        "mixed_questionnaire_versions": len(q_versions) > 1,
        "status": "DATA_AVAILABLE",
        "statistical_state": overall_state,
        "message": f"Statistical analysis computed strictly on {study_mode} mode data (N={n_valid} submitted participants).",
        "message_km": f"ស្ថិតិត្រូវបានគណនាដោយផ្អែកតែលើទិន្នន័យរបៀប {study_mode} ប៉ុណ្ណោះ (N={n_valid})។",
        "valid_submitted_participants": n_valid,
        "average_completion_duration_sec": avg_dur,
        "data_collection_period": {
            "first_submission_utc": min(submitted_ts) if submitted_ts else None,
            "last_submission_utc": max(submitted_ts) if submitted_ts else None,
        },
        "response_status_totals": {
            "ANSWERED": tot_ans,
            "NOT_APPLICABLE": tot_na,
            "UNANSWERED": tot_unans,
            "SKIPPED_BY_PARTICIPANT": tot_skip,
            "NOT_PRESENTED": tot_not_pres,
            "valid_numerical_ratings": tot_ans,
            "explicit_not_applicable": tot_na,
            "unanswered": tot_unans,
            "skipped_by_participant": tot_skip,
            "not_presented": tot_not_pres,
            "overall_valid_completion_pct": overall_valid_pct,
        },
        "mode_counts": mode_counts,
        "recruitment_progress": {
            "targets": study["recruitment_plan"]["targets"],
            "total_target": total_target,
            "actual_submitted": n_valid,
            "completion_pct": round(100.0 * n_valid / max(1, total_target), 2),
        },
        "demographics": demographics,
        "task_usability": {
            "state": "AVAILABLE" if task_rows else "NOT_EVALUATED",
            "total_attempts": len(task_rows),
            "by_scenario": scenario_stats,
        },
        "item_statistics": item_statistics,
        "construct_statistics": construct_statistics,
        "reliability_cronbach_alpha": reliability_alpha,
        "exploratory_correlations": exploratory_correlations,
        "nonparametric_group_comparisons": {
            "status": "COMPUTED_EXPLORATORY",
            "state": overall_state,
            "constructs": group_comparisons,
        },
        "expert_ir_evaluation": expert_eval,
        "khmer_language_review": khmer_eval,
        "participant_judgments": {
            "recommendation_count": len(rec_p_rows),
            "recommendation_relevance": compute_descriptive_stats(rec_rel),
            "recommendation_budget_fit": compute_descriptive_stats(rec_bud),
            "recommendation_cambodia_realism": compute_descriptive_stats(rec_real),
            "recommendation_explanation_clarity": compute_descriptive_stats(rec_exp),
            "unrealistic_flags_count": sum(int(r["unrealistic_flag"]) for r in rec_p_rows),
            "financial_count": len(fin_rows),
            "financial_reserve_clarity": compute_descriptive_stats(fin_res),
            "financial_cost_realism": compute_descriptive_stats(fin_cost),
            "financial_risk_clarity": compute_descriptive_stats(fin_risk),
            "financial_disclaimer_noticed_counts": dict(fin_disc_choices),
            "conversation_count": len(conv_p_rows),
            "khmer_naturalness": compute_descriptive_stats(conv_nat),
            "khmer_clarity": compute_descriptive_stats(conv_clr),
            "khmer_grammar": compute_descriptive_stats(conv_grm),
            "khmer_vocabulary": compute_descriptive_stats(conv_voc),
            "khmer_context_understanding": compute_descriptive_stats(conv_int),
            "feedback_count": int(fb_count),
        },
        "methodological_notes": methodological_notes,
    }


def _compute_expert_ir_summary(expert_rows: list[Any]) -> dict[str, Any]:
    if not expert_rows:
        return {"status": "NOT_EVALUATED", "state": "NOT_EVALUATED", "n_experts": 0, "n_ratings": 0, "n_judged": 0, "n_unjudged": 0, "evaluation_coverage_pct": 0.0}

    experts = sorted({r["participant_id"] for r in expert_rows})
    by_session_sc: dict[tuple[str, str], list[Any]] = defaultdict(list)
    by_unit: dict[tuple[str, str], dict[str, int]] = defaultdict(dict)
    ai_top5_scores: list[int] = []
    control_scores: list[int] = []
    n_judged = 0
    n_unjudged = 0
    explicit_zero_count = 0

    for r in expert_rows:
        by_session_sc[(r["participant_id"], r["scenario_code"])].append(r)
        if r["relevance_score"] is None:
            n_unjudged += 1
            continue
        # Explicit 0 (Irrelevant) is a valid judged score!
        n_judged += 1
        rel = int(r["relevance_score"])
        if rel == 0:
            explicit_zero_count += 1
        by_unit[(r["scenario_code"], r["business_id"])][r["participant_id"]] = rel
        if r["is_in_ai_top5"] == 1:
            ai_top5_scores.append(rel)
        else:
            control_scores.append(rel)

    p5_list, ndcg5_list, hit5_list, recall5_list = [], [], [], []
    for rows in by_session_sc.values():
        # NEVER treat unjudged (relevance_score is None) as 0 (Irrelevant)!
        judged_rows = [r for r in rows if r["relevance_score"] is not None]
        top5 = sorted(
            [r for r in judged_rows if r["is_in_ai_top5"] == 1 and r["ai_rank"] is not None],
            key=lambda x: int(x["ai_rank"]),
        )[:5]
        all_rels = [int(r["relevance_score"]) for r in judged_rows]
        top5_rels = [int(r["relevance_score"]) for r in top5]
        if top5_rels:
            rel_in_top5 = sum(1 for x in top5_rels if x >= 2)
            p5_list.append(rel_in_top5 / len(top5_rels))
            hit5_list.append(1.0 if rel_in_top5 >= 1 else 0.0)
            ndcg = compute_ndcg_at_k(top5_rels, all_rels, k=5)
            if ndcg is not None:
                ndcg5_list.append(ndcg)
            total_rel_pool = sum(1 for x in all_rels if x >= 2)
            judged_controls = [r for r in judged_rows if r["is_in_ai_top5"] == 0]
            if total_rel_pool > 0 and len(judged_controls) >= 1:
                recall5_list.append(rel_in_top5 / total_rel_pool)

    units_lists = [list(map(float, d.values())) for d in by_unit.values() if len(d) >= 2]
    k_alpha = compute_krippendorff_alpha_interval(units_lists)

    pair_kappas: list[float] = []
    for i in range(len(experts)):
        for j in range(i + 1, len(experts)):
            e1, e2 = experts[i], experts[j]
            v1, v2 = [], []
            for d in by_unit.values():
                if e1 in d and e2 in d:
                    v1.append(d[e1])
                    v2.append(d[e2])
            if len(v1) >= 2:
                kp = compute_quadratic_weighted_kappa(v1, v2, 0, 3)
                if kp is not None:
                    pair_kappas.append(kp)

    cov_pct = round(100.0 * n_judged / len(expert_rows), 2) if expert_rows else 0.0
    return {
        "status": "COMPUTED" if n_judged > 0 else "INSUFFICIENT_DATA",
        "state": "AVAILABLE" if p5_list else "INSUFFICIENT_DATA",
        "n_experts": len(experts),
        "n_scenario_evaluations": len(by_session_sc),
        "n_ratings": len(expert_rows),
        "n_judged": n_judged,
        "n_unjudged": n_unjudged,
        "explicit_irrelevant_zero_count": explicit_zero_count,
        "evaluation_coverage_pct": cov_pct,
        "precision_at_5_mean": _round_or_none(float(np.mean(p5_list)) if p5_list else None, 4),
        "ndcg_at_5_mean": _round_or_none(float(np.mean(ndcg5_list)) if ndcg5_list else None, 4),
        "hit_at_5_rate": _round_or_none(float(np.mean(hit5_list)) if hit5_list else None, 4),
        "pool_recall_at_5_mean": _round_or_none(float(np.mean(recall5_list)) if recall5_list else None, 4),
        "ai_top5_relevance_stats": compute_descriptive_stats(ai_top5_scores),
        "control_candidates_relevance_stats": compute_descriptive_stats(control_scores),
        "inter_rater_reliability": {
            "status": "COMPUTED" if (k_alpha is not None or pair_kappas) else "INSUFFICIENT_DATA",
            "state": "AVAILABLE" if (k_alpha is not None or pair_kappas) else "INSUFFICIENT_DATA",
            "overlapping_units": len(units_lists),
            "krippendorff_alpha_interval": _round_or_none(k_alpha, 4),
            "mean_quadratic_weighted_kappa": _round_or_none(float(np.mean(pair_kappas)) if pair_kappas else None, 4),
        },
    }


def _compute_khmer_review_summary(khmer_rows: list[Any]) -> dict[str, Any]:
    if not khmer_rows:
        return {"status": "NOT_EVALUATED", "state": "NOT_EVALUATED", "n_reviews": 0}
    scores_by_c: dict[str, list[int]] = defaultdict(list)
    flag_counts: Counter = Counter()
    for r in khmer_rows:
        sc_map = json.loads(r["criteria_scores_json"] or "{}")
        for k, v in sc_map.items():
            if isinstance(v, int) and 1 <= v <= 5:
                scores_by_c[k].append(v)
        for fl in json.loads(r["issue_flags_json"] or "[]"):
            flag_counts[fl] += 1

    criteria_summary = {}
    for c in KHMER_REVIEW_CRITERIA:
        code = c["code"]
        criteria_summary[code] = {
            "label_en": c["label_en"],
            "label_km": c["label_km"],
            **compute_descriptive_stats(scores_by_c.get(code, [])),
        }
    return {
        "status": "COMPUTED",
        "state": "AVAILABLE",
        "n_reviews": len(khmer_rows),
        "n_reviewers": len({r["participant_id"] for r in khmer_rows}),
        "criteria": criteria_summary,
        "issue_flag_counts": {f["code"]: int(flag_counts.get(f["code"], 0)) for f in KHMER_ISSUE_FLAGS},
    }
