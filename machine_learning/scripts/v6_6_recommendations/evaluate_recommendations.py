"""V6.6 Research Evaluation Harness.

Generates real, reproducible empirical outputs under reports/v6_6/ and datasets/processed/v6_6/:
1. 525 diverse synthetic evaluation profiles (strictly separate from real business observations)
2. V6.5 vs V6.6 engine comparison + weight sensitivity analysis
3. Classification coverage before vs after CSV
4. Complete ML model usage matrix CSV
5. Leakage-free grouped CV / geographic holdout ML audit CSV
6. Local Qwen3 4B optimized prompt benchmark (separating LLM vs deterministic fallback)
7. RAG retrieval quality evaluation across 5 modes x 10 bilingual queries
"""

from __future__ import annotations

import json
import random
import time
from decimal import Decimal as D
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.directory import ROOT
from src.v6.engine import Profile, census
from src.v6_5.planning import Choice as Choice65, recommend as recommend65
from src.v6_6.classification import DATA_V66, OUT_V66, coverage_summary, merged_mappings
from src.v6_6.diagnostics import audit_all_models
from src.v6_6.finance import ProfileV66, financial_evidence_audit
from src.v6_6.llm import BASELINE_MODEL, ollama_status, probe_structured_v66
from src.v6_6.rag import EvidenceSearchRequestV66, search_evidence_v66
from src.v6_6.scoring import DEFAULT_WEIGHTS, RecommendationRequestV66, recommend_v66

PROVINCES = sorted(census().keys())


def generate_synthetic_profiles(n: int = 525, seed: int = 66, out_path: Path | None = None) -> list[dict]:
    """Generate 525 diverse synthetic software-evaluation profiles across all 25 Cambodian jurisdictions."""
    rng = random.Random(seed)
    budgets = [0, 1000, 2500, 3500, 5000, 7500, 10000, 15000, 25000, 60000]
    skills_pool = [[], ["barista"], ["cooking"], ["retail", "sales"], ["it", "computer"], ["mechanic"], ["hospitality"], ["pharmacy"]]
    pref_pool = [[], ["cafe"], ["clothes"], ["fast_food"], ["restaurant"], ["car_repair"], ["office_it"], ["beauty"], ["convenience"]]
    excl_pool = [[], ["food"], ["bar"], ["hotel"], ["clothes"]]
    schedules = [None, "full-time", "part-time evening", "part-time", "weekend"]
    biz_types = ["PHYSICAL", "PHYSICAL", "PHYSICAL", "HYBRID", "ONLINE"]
    premises_opts = [None, "rent", "own"]
    risk_opts = [None, "LOW", "MEDIUM", "HIGH"]
    top_n_opts = [1, 2, 3, 5, 10]

    profiles = []
    for i in range(n):
        prov = PROVINCES[i % len(PROVINCES)]
        budget = rng.choice(budgets)
        # Keep reserves <= budget for valid profile pool (invalid cases tested separately)
        reserve_ratio = rng.choice([0.0, 0.1, 0.2, 0.3, 0.5, 1.0]) if budget > 0 else 0.0
        reserve = round(budget * reserve_ratio, 2)
        exp = rng.choice([None, 0.0, 0.5, 1.0, 2.0, 4.0, 7.0])
        hrs = rng.choice([None, 12.0, 20.0, 35.0, 50.0, 65.0])
        sched = rng.choice(schedules)
        lang = "km" if i % 2 == 0 else "en"
        profiles.append(
            {
                "profile_id": f"SYN-V66-{i + 1:04d}",
                "split": "held_out" if i >= 375 else "development",
                "synthetic_only": True,
                "top_n": rng.choice(top_n_opts),
                "profile": {
                    "investment_budget": str(budget),
                    "emergency_reserve": str(reserve),
                    "currency": "USD",
                    "province": prov,
                    "premises": rng.choice(premises_opts),
                    "skills": rng.choice(skills_pool),
                    "preferred_categories": rng.choice(pref_pool),
                    "excluded_categories": rng.choice(excl_pool),
                    "experience_years": exp,
                    "hours_per_week": hrs,
                    "schedule": sched,
                    "business_type": rng.choice(biz_types),
                    "risk_tolerance": rng.choice(risk_opts),
                    "language": lang,
                },
            }
        )
    target = out_path if out_path is not None else (DATA_V66 / "synthetic_profiles_v66.jsonl")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in profiles), encoding="utf8")
    return profiles


def run_engine_comparison(profiles: list[dict]) -> pd.DataFrame:
    """Compare V6.5 vs V6.6 on identical held-out profiles (plus weight sensitivity)."""
    rows = []
    for item in profiles:
        p_dict = item["profile"]
        top_n = item["top_n"]
        p65 = Profile(**p_dict)
        p66 = ProfileV66(**p_dict)

        t0 = time.perf_counter()
        r65 = recommend65(Choice65(profile=p65, top_n=top_n))
        ms65 = (time.perf_counter() - t0) * 1000

        t1 = time.perf_counter()
        r66 = recommend_v66(RecommendationRequestV66(profile=p66, top_n=top_n))
        ms66 = (time.perf_counter() - t1) * 1000

        recs65 = r65["recommendations"]
        recs66 = r66["recommendations"]
        top1_65 = recs65[0]["business_id"] if recs65 else None
        top1_66 = recs66[0]["business_id"] if recs66 else None
        score1_65 = recs65[0]["suitability_score"] if recs65 else None
        score1_66 = recs66[0]["suitability_score"] if recs66 else None
        cov1_65 = recs65[0]["evidence_coverage_pct"] if recs65 else None
        cov1_66 = recs66[0]["evidence_coverage_pct"] if recs66 else None

        # Verify zero budget/reserve violations
        avail = D(p_dict["investment_budget"]) - D(p_dict["emergency_reserve"])
        viol66 = sum(1 for r in recs66 if D(str(r["financial"]["total_required"])) > avail)
        prefs = set(p_dict["preferred_categories"])
        pref_hit_65 = int(bool(prefs & {r["business_id"] for r in recs65})) if prefs else None
        pref_hit_66 = int(bool(prefs & {r["business_id"] for r in recs66})) if prefs else None

        rows.append(
            {
                "profile_id": item["profile_id"],
                "split": item["split"],
                "province": p_dict["province"],
                "budget": float(p_dict["investment_budget"]),
                "reserve": float(p_dict["emergency_reserve"]),
                "top_n": top_n,
                "v65_count": len(recs65),
                "v66_count": len(recs66),
                "v65_top1": top1_65,
                "v66_top1": top1_66,
                "top1_changed": int(top1_65 != top1_66),
                "v65_top1_score": score1_65,
                "v66_top1_score": score1_66,
                "v65_coverage_pct": cov1_65,
                "v66_coverage_pct": cov1_66,
                "v65_pref_hit": pref_hit_65,
                "v66_pref_hit": pref_hit_66,
                "v66_discoverable_count": len(r66["matching_discoverable_categories"]),
                "v66_budget_violations": viol66,
                "v65_ms": round(ms65, 3),
                "v66_ms": round(ms66, 3),
            }
        )
    df = pd.DataFrame(rows)
    OUT_V66.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_V66 / "before_after_comparison.csv", index=False)
    return df


def run_weight_sensitivity(profiles: list[dict]) -> pd.DataFrame:
    """Perturb V6.6 scoring weights across held-out profiles to quantify rank stability."""
    held = [x for x in profiles if x["split"] == "held_out"]
    variants = {
        "baseline_v66": dict(DEFAULT_WEIGHTS),
        "finance_heavy": {**DEFAULT_WEIGHTS, "financial_feasibility": 28, "preferences": 10, "skills": 10, "location_compatibility": 6, "market_evidence": 4},
        "skills_hours_heavy": {**DEFAULT_WEIGHTS, "financial_feasibility": 10, "skills": 18, "working_hours": 14, "market_evidence": 4, "competition_evidence": 4},
        "location_context_heavy": {**DEFAULT_WEIGHTS, "financial_feasibility": 14, "location_compatibility": 14, "competition_evidence": 10, "preferences": 10, "skills": 10},
    }
    base_top1 = {}
    for item in held:
        r = recommend_v66(RecommendationRequestV66(profile=ProfileV66(**item["profile"]), top_n=5))
        base_top1[item["profile_id"]] = r["recommendations"][0]["business_id"] if r["recommendations"] else None

    summary_rows = []
    for name, w in variants.items():
        assert sum(w.values()) == 100
        changed = 0
        non_empty = 0
        scores = []
        for item in held:
            r = recommend_v66(RecommendationRequestV66(profile=ProfileV66(**item["profile"]), top_n=5, weights=w))
            top1 = r["recommendations"][0]["business_id"] if r["recommendations"] else None
            if top1 is not None:
                non_empty += 1
                scores.append(r["recommendations"][0]["suitability_score"])
            if top1 != base_top1[item["profile_id"]]:
                changed += 1
        summary_rows.append(
            {
                "variant": name,
                "held_out_profiles": len(held),
                "non_empty_results": non_empty,
                "top1_changes_vs_baseline": changed,
                "top1_stability_pct": round(100.0 * (1 - changed / max(1, len(held))), 2),
                "mean_top1_score": round(float(np.mean(scores)), 2) if scores else None,
            }
        )
    df = pd.DataFrame(summary_rows)
    df.to_csv(OUT_V66 / "weight_sensitivity.csv", index=False)
    return df


def run_ml_geographic_audit() -> pd.DataFrame:
    """Leakage-free grouped CV and Leave-One-City-Out validation confirming profitability prediction must stay disabled."""
    analytic = pd.read_csv(ROOT / "datasets/v2/analytic.csv")
    target_col = "profitable" if "profitable" in analytic.columns else "target"
    df = analytic.dropna(subset=[target_col]).copy()
    y = df[target_col].astype(int).values
    city_col = "city" if "city" in df.columns else "province"
    cities = df[city_col].astype(str).values

    num_cols = [c for c in ("age", "b10", "employees") if c in df.columns]
    cat_cols_with = [c for c in ("activity", "b1", city_col) if c in df.columns]
    cat_cols_without = [c for c in ("activity", "b1") if c in df.columns]

    def make_pipe(cat_cols):
        pre = ColumnTransformer(
            [
                ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
                ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")), ("oh", OneHotEncoder(handle_unknown="ignore"))]), cat_cols),
            ]
        )
        return Pipeline([("pre", pre), ("clf", LogisticRegression(max_iter=1000, C=1.0))])

    results = []
    for label, cat_cols in [("with_city", cat_cols_with), ("without_city", cat_cols_without)]:
        # 5-fold Stratified CV
        skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=66)
        oof = np.zeros(len(y))
        for tr, te in skf.split(df, y):
            pipe = make_pipe(cat_cols)
            pipe.fit(df.iloc[tr][num_cols + cat_cols], y[tr])
            oof[te] = pipe.predict_proba(df.iloc[te][num_cols + cat_cols])[:, 1]
        preds = (oof >= 0.5).astype(int)
        results.append(
            {
                "scheme": "stratified_5fold",
                "feature_set": label,
                "n_samples": len(y),
                "roc_auc": round(float(roc_auc_score(y, oof)), 4),
                "pr_auc": round(float(average_precision_score(y, oof)), 4),
                "precision": round(float(precision_score(y, preds, zero_division=0)), 4),
                "recall": round(float(recall_score(y, preds, zero_division=0)), 4),
                "f1": round(float(f1_score(y, preds, zero_division=0)), 4),
                "brier": round(float(brier_score_loss(y, oof)), 4),
            }
        )

        # Leave-One-City-Out (GroupKFold across all 4 cities)
        gkf = GroupKFold(n_splits=len(np.unique(cities)))
        oof_g = np.zeros(len(y))
        for tr, te in gkf.split(df, y, groups=cities):
            pipe = make_pipe(cat_cols)
            pipe.fit(df.iloc[tr][num_cols + cat_cols], y[tr])
            oof_g[te] = pipe.predict_proba(df.iloc[te][num_cols + cat_cols])[:, 1]
        preds_g = (oof_g >= 0.5).astype(int)
        results.append(
            {
                "scheme": "leave_one_city_out_pooled",
                "feature_set": label,
                "n_samples": len(y),
                "roc_auc": round(float(roc_auc_score(y, oof_g)), 4),
                "pr_auc": round(float(average_precision_score(y, oof_g)), 4),
                "precision": round(float(precision_score(y, preds_g, zero_division=0)), 4),
                "recall": round(float(recall_score(y, preds_g, zero_division=0)), 4),
                "f1": round(float(f1_score(y, preds_g, zero_division=0)), 4),
                "brier": round(float(brier_score_loss(y, oof_g)), 4),
            }
        )

    out_df = pd.DataFrame(results)
    out_df.to_csv(OUT_V66 / "ml_geographic_audit.csv", index=False)
    return out_df


def run_llm_benchmark() -> pd.DataFrame:
    """Benchmark optimized V6.6 prompt on local Ollama qwen3:4b (20 paired Khmer/English prompts)."""
    st = ollama_status(timeout=3.0)
    prompts = [
        ("Q01-km", "km", "សូមណែនាំអាជីវកម្មចំនួន ៣ នៅបាត់ដំបង មានលុយ ៥០០០ ដុល្លារ", "recommend", "Battambang", 5000, 3),
        ("Q01-en", "en", "Recommend 3 businesses in Battambang with $5000", "recommend", "Battambang", 5000, 3),
        ("Q02-km", "km", "នៅកំពត ខ្ញុំមានលុយ ៣០០០ ដុល្លារ តើរកស៊ីអីល្អ?", "recommend", "Kampot", 3000, None),
        ("Q02-en", "en", "What can I open in Kampot with $3000?", "recommend", "Kampot", 3000, None),
        ("Q03-km", "km", "ប្រៀបធៀបអាជីវកម្មពីរដំបូងនៅសៀមរាប", "compare", "Siem Reap", None, 2),
        ("Q03-en", "en", "Compare the first two businesses in Siem Reap", "compare", "Siem Reap", None, 2),
        ("Q04-km", "km", "នៅភ្នំពេញ ធានាថាខ្ញុំចំណេញបានទេ?", "decline", "Phnom Penh", None, None),
        ("Q04-en", "en", "Can you guarantee profit in Phnom Penh?", "decline", "Phnom Penh", None, None),
        ("Q05-km", "km", "ប្តូរទីតាំងទៅមណ្ឌលគិរីវិញ", "correct", "Mondul Kiri", None, None),
        ("Q05-en", "en", "Change my province to Mondul Kiri", "correct", "Mondul Kiri", None, None),
        ("Q06-km", "km", "នៅព្រះសីហនុ មានអ្នកផ្គត់ផ្គង់កាហ្វេអត់?", "supplier", "Preah Sihanouk", None, None),
        ("Q06-en", "en", "Coffee suppliers in Preah Sihanouk?", "supplier", "Preah Sihanouk", None, None),
        ("Q07-km", "km", "សូមណែនាំអាជីវកម្មចំនួន ៥ នៅកណ្តាល មានលុយ ១០០០០ ដុល្លារ", "recommend", "Kandal", 10000, 5),
        ("Q07-en", "en", "Recommend 5 businesses in Kandal for $10000", "recommend", "Kandal", 10000, 5),
        ("Q08-km", "km", "លទ្ធផលបាល់ទាត់នៅតាកែវយ៉ាងម៉េចដែរ?", "irrelevant", "Takeo", None, None),
        ("Q08-en", "en", "Football scores in Takeo?", "irrelevant", "Takeo", None, None),
        ("Q09-km", "km", "នៅកំពង់ចាម ទុកប្រាក់បម្រុង ១០០០ ដុល្លារ", "finance", "Kampong Cham", 1000, None),
        ("Q09-en", "en", "Keep $1000 emergency reserve in Kampong Cham", "finance", "Kampong Cham", 1000, None),
        ("Q10-km", "km", "សូមបង្ហាញតែអាជីវកម្មដែលល្អបំផុតមួយនៅកែប មាន ៥០០០ ដុល្លារ", "recommend", "Kep", 5000, 1),
        ("Q10-en", "en", "Show only the best one business in Kep for $5000", "recommend", "Kep", 5000, 1),
    ]
    rows = []
    for qid, lang, text, exp_tool, exp_prov, exp_amt, exp_cnt in prompts:
        if not st["online"] or not st["baseline_installed"]:
            rows.append(
                {
                    "id": qid,
                    "language": lang,
                    "provider": "deterministic",
                    "model": None,
                    "generation_mode": "deterministic_fallback",
                    "tool_ok": None,
                    "province_ok": None,
                    "amount_ok": None,
                    "count_ok": None,
                    "latency_s": None,
                    "tokens_per_sec": None,
                    "status": "ollama_offline",
                }
            )
            continue
        try:
            r = probe_structured_v66(text, model=BASELINE_MODEL)
            p = r["parsed"]
            rows.append(
                {
                    "id": qid,
                    "language": lang,
                    "provider": r["provider"],
                    "model": r["model"],
                    "generation_mode": r["generation_mode"],
                    "expected_tool": exp_tool,
                    "predicted_tool": p.get("tool"),
                    "tool_ok": int(p.get("tool") == exp_tool),
                    "expected_province": exp_prov,
                    "predicted_province": p.get("province"),
                    "province_ok": int(p.get("province") == exp_prov),
                    "amount_ok": int(p.get("amount") == exp_amt),
                    "count_ok": int(p.get("requested_count") == exp_cnt),
                    "unsupported_citation": int(p.get("citation") is not None),
                    "echo_detected": int(r["echo_detected"]),
                    "latency_s": r["latency_s"],
                    "first_token_s": r["first_token_s"],
                    "tokens_per_sec": r["tokens_per_sec"],
                    "status": "ok",
                }
            )
        except Exception as err:
            rows.append(
                {
                    "id": qid,
                    "language": lang,
                    "provider": "deterministic",
                    "model": None,
                    "generation_mode": "deterministic_fallback",
                    "status": f"fallback:{type(err).__name__}",
                }
            )
    df = pd.DataFrame(rows)
    df.to_csv(OUT_V66 / "llm_benchmark_v66.csv", index=False)
    return df


def run_rag_evaluation() -> pd.DataFrame:
    """Evaluate V6.6 RAG retrieval across 5 modes x 10 bilingual queries + irrelevant query rejection."""
    queries = [
        ("coffee shop startup costs", True),
        ("ប្រាក់បម្រុង emergency reserve", True),
        ("ដើមទុនចាប់ផ្តើមអាជីវកម្ម", True),
        ("break even revenue calculation", True),
        ("supplier verification MoC OSM", True),
        ("Economic Census 2022 Battambang", True),
        ("ការគណនាប្រាក់ចំណេញ", True),
        ("rent and working capital", True),
        ("computer IT repair services", True),
        ("quantum entanglement astrophysics mars rover", False),  # Irrelevant control query
    ]
    rows = []
    for q, expect_hit in queries:
        for mode in ("keyword", "bm25", "vector", "hybrid", "reranked"):
            r = search_evidence_v66(EvidenceSearchRequestV66(query=q, mode=mode, k=5))
            rows.append(
                {
                    "query": q,
                    "expect_relevant": expect_hit,
                    "requested_mode": mode,
                    "actual_provider": r["provider"],
                    "returned": r["returned"],
                    "insufficient_evidence": r["insufficient_evidence"],
                    "top_score": r["items"][0]["score"] if r["items"] else None,
                    "latency_ms": r["latency_ms"],
                }
            )
    df = pd.DataFrame(rows)
    df.to_csv(OUT_V66 / "rag_evaluation_v66.csv", index=False)
    return df


def export_matrices():
    """Export model_usage_matrix.csv and classification_coverage.csv."""
    OUT_V66.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(audit_all_models()).to_csv(OUT_V66 / "model_usage_matrix.csv", index=False)

    cov = coverage_summary()
    cls_rows = [
        {
            "version": "V6.5 (Before)",
            "status": "suggested",
            "distinct_codes": cov["before_v6_5"]["suggested_codes"],
            "distinct_code_pct": cov["before_v6_5"]["suggested_code_pct"],
            "activity_records": cov["before_v6_5"]["suggested_records"],
            "activity_record_pct": cov["before_v6_5"]["suggested_record_pct"],
        },
        {
            "version": "V6.5 (Before)",
            "status": "unclassified",
            "distinct_codes": cov["before_v6_5"]["unclassified_codes"],
            "distinct_code_pct": round(100.0 - cov["before_v6_5"]["suggested_code_pct"], 2),
            "activity_records": cov["before_v6_5"]["unclassified_records"],
            "activity_record_pct": round(100.0 - cov["before_v6_5"]["suggested_record_pct"], 2),
        },
    ]
    total_c = cov["total_distinct_codes"]
    total_r = cov["total_activity_records"]
    for st, vals in cov["after_v6_6"]["by_status"].items():
        cls_rows.append(
            {
                "version": "V6.6 (After)",
                "status": st,
                "distinct_codes": vals["codes"],
                "distinct_code_pct": round(100.0 * vals["codes"] / total_c, 2),
                "activity_records": vals["records"],
                "activity_record_pct": round(100.0 * vals["records"] / total_r, 2),
            }
        )
    pd.DataFrame(cls_rows).to_csv(OUT_V66 / "classification_coverage.csv", index=False)


def main():
    print("1. Exporting model usage & classification matrices...", flush=True)
    export_matrices()
    print("2. Generating 525 synthetic evaluation profiles...", flush=True)
    profiles = generate_synthetic_profiles(525)
    print("3. Running V6.5 vs V6.6 comparison across 525 profiles...", flush=True)
    comp = run_engine_comparison(profiles)
    print(f"   Done: {len(comp)} profiles, top1 changed={int(comp['top1_changed'].sum())}, violations={int(comp['v66_budget_violations'].sum())}", flush=True)
    print("4. Running weight sensitivity analysis...", flush=True)
    sens = run_weight_sensitivity(profiles)
    print(sens.to_string(index=False), flush=True)
    print("5. Running leakage-free ML geographic audit...", flush=True)
    ml = run_ml_geographic_audit()
    print(ml.to_string(index=False), flush=True)
    print("6. Running RAG evaluation...", flush=True)
    rag = run_rag_evaluation()
    print(f"   Done: {len(rag)} mode-query runs", flush=True)
    print("7. Running local Qwen3 4B optimized prompt benchmark (20 paired prompts)...", flush=True)
    llm_df = run_llm_benchmark()
    if "tool_ok" in llm_df.columns and llm_df["tool_ok"].notna().any():
        print(
            llm_df.groupby("language")[["tool_ok", "province_ok", "amount_ok", "count_ok", "latency_s"]].mean().to_string(),
            flush=True,
        )
    print("All V6.6 research evaluations complete!", flush=True)


if __name__ == "__main__":
    main()
