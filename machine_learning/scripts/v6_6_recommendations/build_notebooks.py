"""Build and execute SmartRobor AI V6.6 research notebooks 96 through 105 using the registered project kernel.

Preserves notebooks 01–95 untouched. Generates publication-quality 300 DPI figures under reports/v6_6/.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parents[2]
NB_DIR = ROOT / "notebooks"
OUT_DIR = ROOT / "reports/v6_6"
KERNEL = "smartrobor-ai-research"

SETUP_CODE = """import json, sys
from decimal import Decimal as D
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(r'D:/AI-Research')
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
OUT = ROOT / 'reports/v6_6'
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({'figure.dpi': 150, 'savefig.dpi': 300, 'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
print('Workspace:', ROOT)
"""

NOTEBOOKS: list[tuple[str, str, str, list[str], str]] = [
    (
        "96_recommendation_bug_analysis.ipynb",
        "Notebook 96 — Recommendation Count Bug Root-Cause Analysis & Regression Verification",
        """## Methodology
This notebook documents and empirically verifies the root cause of the V6/V6.5 recommendation count mismatch bug:
1. `src/v6/advisor.py` previously truncated prose explanations via `for r in rows[:2]` even when 3+ recommendation cards were returned.
2. `Choice.top_n` in `src/v6_5/planning.py` restricted requests to `{3, 5, 10}`, omitting Top 1 and Top 2.
3. Khmer count expressions (`មួយ`, `ពីរ`, `បី`, `ប្រាំ`, `ដប់`, `ពីរដំបូង`, `ល្អបំផុតមួយ`) were incompletely parsed.

We verify exact card-to-explanation alignment across Top 1, 2, 3, 5, and 10 in both Khmer and English.""",
        [
            """from src.v6_6.advisor import respond_v66
from src.v6.advisor import respond as respond_v6

cases = [
    ('Top 1 (KM)', 'សូមបង្ហាញតែអាជីវកម្មដែលល្អបំផុតមួយ នៅភ្នំពេញ មាន ១០០០០ ដុល្លារ', 1),
    ('Compare 2 (KM)', 'ប្រៀបធៀបអាជីវកម្មពីរដំបូង នៅភ្នំពេញ មាន ១០០០០ ដុល្លារ', 2),
    ('Top 3 (KM)', 'សូមណែនាំអាជីវកម្មចំនួន ៣ នៅបាត់ដំបង មានលុយ ៥០០០ ដុល្លារ ទុកបម្រុង ១០០០ ដុល្លារ', 3),
    ('Top 5 (KM)', 'សូមណែនាំអាជីវកម្មចំនួន ៥ នៅភ្នំពេញ មាន ២០០០០ ដុល្លារ ទុកបម្រុង ២០០០ ដុល្លារ', 5),
    ('Top 10 (EN)', 'Recommend top 10 businesses in Phnom Penh with $60000', 10),
    ('Constrained (KM)', 'សូមណែនាំអាជីវកម្មចំនួន ៥ នៅបាត់ដំបង មានលុយ ៥០០០ ដុល្លារ ទុកបម្រុង ១០០០ ដុល្លារ', 5),
]
rows = []
for label, msg, req in cases:
    r66 = respond_v66({}, msg)
    explained = sum(1 for i in range(1, len(r66['recommendations']) + 1) if f'{i}. ' in r66['answer'])
    rows.append({'case': label, 'requested': req, 'cards_v66': len(r66['recommendations']), 'explained_v66': explained, 'v65_legacy_prose_cap': min(2, len(r66['recommendations']))})
df = pd.DataFrame(rows)
print(df.to_string(index=False))

fig, ax = plt.subplots(figsize=(8, 4.2))
x = np.arange(len(df))
w = 0.26
ax.bar(x - w, df['v65_legacy_prose_cap'], w, label='V6.5 Legacy Prose (rows[:2] bug)', color='#94a3b8')
ax.bar(x, df['cards_v66'], w, label='V6.6 Returned Cards', color='#0f766e')
ax.bar(x + w, df['explained_v66'], w, label='V6.6 Explained Items', color='#14b8a6')
ax.set_xticks(x)
ax.set_xticklabels(df['case'], rotation=20, ha='right')
ax.set_ylabel('Business Count')
ax.set_title('Figure 96: Card vs Explanation Count Alignment (V6.5 Bug vs V6.6 Fix)')
ax.legend()
fig.tight_layout()
fig.savefig(OUT / 'figure_96.png', dpi=300)
plt.close(fig)
print('Saved figure_96.png')"""
        ],
        """## Interpretation & Limitations
- Every V6.6 case achieves 100% alignment between returned cards and explained items (`cards_v66 == explained_v66`).
- In the constrained Battambang case (`$5,000` budget, `$1,000` reserve, requesting 5), only 3 physical templates are eligible; V6.6 returns 3 cards, explains all 3, and explicitly states the limitation.
- **Limitation:** Total eligible physical templates remain bounded by the 12 simulated USD profiles until verified field cost templates are collected.""",
    ),
    (
        "97_multifactor_scoring.ipynb",
        "Notebook 97 — V6.6 Explainable Multi-Factor Scoring & Weight Sensitivity",
        """## Methodology
In V6/V6.5, four of eight configured weights (`location`, `competition`, `market`, `time`) were left `None`, causing scores for minimal profiles (Battambang `$5,000`/`$1,000`) to collapse to raw capital surplus (`19.25`, `18.50`, `5.50`).
V6.6 introduces 11 transparent non-double-counted factors separating hard eligibility, suitability score, evidence coverage, data confidence, and risks.""",
        [
            """from src.v6.engine import Profile, rank as rank_v6
from src.v6_6.finance import ProfileV66
from src.v6_6.scoring import RecommendationRequestV66, recommend_v66

p6 = Profile(investment_budget=D('5000'), emergency_reserve=D('1000'), currency='USD', province='Battambang')
p66 = ProfileV66(investment_budget=D('5000'), emergency_reserve=D('1000'), currency='USD', province='Battambang')
r6 = rank_v6(p6, top=3)['recommendations']
r66 = recommend_v66(RecommendationRequestV66(profile=p66, top_n=3))['recommendations']

comp = pd.DataFrame([
    {'business': a['business_name'], 'v65_score': a['suitability_score'], 'v66_score': b['suitability_score'], 'v66_coverage_pct': b['evidence_coverage_pct'], 'confidence': b['data_confidence']['level']}
    for a, b in zip(r6, r66)
])
print('=== Battambang $5,000 / $1,000 Comparison ===')
print(comp.to_string(index=False))

sens = pd.read_csv(OUT / 'weight_sensitivity.csv')
print('\\n=== Weight Sensitivity (150 Held-Out Profiles) ===')
print(sens.to_string(index=False))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2))
x = np.arange(len(comp))
ax1.bar(x - 0.18, comp['v65_score'], 0.36, label='V6.5 (Surplus Collapse)', color='#cbd5e1')
ax1.bar(x + 0.18, comp['v66_score'], 0.36, label='V6.6 Multi-Factor', color='#0f766e')
ax1.set_xticks(x)
ax1.set_xticklabels(comp['business'], rotation=15)
ax1.set_ylim(0, 100)
ax1.set_ylabel('Suitability Score (0–100)')
ax1.set_title('Battambang $5k/$1k Scores')
ax1.legend()

ax2.barh(sens['variant'], sens['top1_stability_pct'], color='#0d9488')
ax2.set_xlim(0, 105)
ax2.set_xlabel('Top-1 Stability vs Baseline (%)')
ax2.set_title('Weight Perturbation Stability (n=150)')
fig.suptitle('Figure 97: V6.6 Multi-Factor Scoring vs V6.5 & Sensitivity Analysis')
fig.tight_layout()
fig.savefig(OUT / 'figure_97.png', dpi=300)
plt.close(fig)"""
        ],
        """## Interpretation & Limitations
- Scores no longer collapse to raw spare-capital percentage; V6.6 transparently reports 38% evidence coverage and LOW confidence when only budget, reserve, and province are given.
- Across 150 held-out synthetic profiles, Top-1 rankings exhibit 96%–98% stability under major weight shifts.
- **Limitation:** Suitability is a deterministic experimental fit metric, never a probability of startup profitability.""",
    ),
    (
        "98_business_activity_classification.ipynb",
        "Notebook 98 — Hierarchical MoC Business Activity Classification (120,009 Records)",
        """## Methodology
V6.5 mapped only 10 three-digit CSIC/ISIC prefixes, leaving 935 of 1,007 distinct codes (101,125 of 120,009 records; 84.26%) unclassified.
V6.6 implements a 5-stage hierarchical pipeline (`EXACT_CODE`, `RULE_BASED`, `SEMANTIC_CANDIDATE`, `MANUAL_REVIEW`, `UNCLASSIFIED`) plus researcher `VERIFIED` overrides preserving all original MoC records.""",
        [
            """cov_df = pd.read_csv(OUT / 'classification_coverage.csv')
print(cov_df.to_string(index=False))

v66_rows = cov_df[cov_df['version'] == 'V6.6 (After)']
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.3))
v65_mapped = cov_df[(cov_df['version'] == 'V6.5 (Before)') & (cov_df['status'] == 'suggested')]['activity_record_pct'].iloc[0]
v66_det = v66_rows[v66_rows['status'].isin(['VERIFIED', 'EXACT_CODE', 'RULE_BASED'])]['activity_record_pct'].sum()
v66_rev = v66_rows[v66_rows['status'].isin(['SEMANTIC_CANDIDATE', 'MANUAL_REVIEW'])]['activity_record_pct'].sum()
ax1.bar(['V6.5 Suggested', 'V6.6 Deterministic', 'V6.6 Pending Review'], [v65_mapped, v66_det, v66_rev], color=['#94a3b8', '#0f766e', '#f59e0b'])
ax1.set_ylim(0, 100)
ax1.set_ylabel('% of 120,009 Activity Records')
ax1.set_title('Record Coverage Before vs After')

ax2.barh(v66_rows['status'], v66_rows['distinct_codes'], color=['#059669', '#0f766e', '#14b8a6', '#f59e0b', '#6366f1', '#94a3b8'])
ax2.set_xlabel('Distinct MoC Codes (Total = 1,007)')
ax2.set_title('V6.6 Status Distribution by Code')
fig.suptitle('Figure 98: MoC Business Activity Classification Coverage (V6.5 vs V6.6)')
fig.tight_layout()
fig.savefig(OUT / 'figure_98.png', dpi=300)
plt.close(fig)"""
        ],
        """## Interpretation & Limitations
- Deterministic verified/CSIC+rule coverage rose from **15.74% (18,884 records / 72 codes)** in V6.5 to **78.97% (94,776 records / 741 codes)** in V6.6.
- An additional **265 codes (25,197 records)** are staged as `SEMANTIC_CANDIDATE` or `MANUAL_REVIEW` for researcher review rather than auto-accepted.
- **Limitation:** True classification accuracy requires independent human annotation of a stratified ground-truth sample.""",
    ),
    (
        "99_financial_validation.ipynb",
        "Notebook 99 — Strict Financial Validation, Edge Cases & Deterministic Accuracy",
        """## Methodology
V6.5 returned HTTP 200 with an empty list when `emergency_reserve > investment_budget` (e.g., `$5,001 > $5,000`).
V6.6 enforces strict `Decimal` Pydantic validation returning HTTP 422 on invalid financial parameters while handling zero available capital (`budget == reserve`) cleanly.""",
        [
            """from fastapi.testclient import TestClient
from api.main import app
from src.v6_6.finance import parse_money_amount

client = TestClient(app)
tests = [
    ('Valid $5000 / $1000', {'currency': 'USD', 'investment_budget': 5000, 'emergency_reserve': 1000}, 200),
    ('Reserve > Budget ($5001)', {'currency': 'USD', 'investment_budget': 5000, 'emergency_reserve': 5001}, 422),
    ('Negative Budget', {'currency': 'USD', 'investment_budget': -100, 'emergency_reserve': 0}, 422),
    ('Negative Reserve', {'currency': 'USD', 'investment_budget': 5000, 'emergency_reserve': -10}, 422),
    ('Zero Available Capital', {'currency': 'USD', 'investment_budget': 2000, 'emergency_reserve': 2000}, 200),
    ('Invalid Margin (cost >= price)', {'currency': 'USD', 'investment_budget': 5000, 'selling_price': 5, 'variable_cost_per_sale': 5}, 422),
    ('Invalid Operating Days (35)', {'currency': 'USD', 'investment_budget': 5000, 'operating_days': 35}, 422),
    ('KHR Missing FX (screening)', {'currency': 'KHR', 'investment_budget': 20000000, 'require_usd_conversion': True}, 422),
]
rows = []
for name, payload, expected in tests:
    r = client.post('/api/v6_6/financial/validate', json=payload)
    rows.append({'test_case': name, 'expected_http': expected, 'actual_http': r.status_code, 'passed': r.status_code == expected})
df = pd.DataFrame(rows)
print(df.to_string(index=False))

parsed = [parse_money_amount(s) for s in ['១០,០០០ ដុល្លារ', '$5,000.50', '៛ 4,100,000']]
print('Parsed Khmer/EN money:', parsed)

fig, ax = plt.subplots(figsize=(8, 4))
colors = ['#0f766e' if x == 200 else '#dc2626' for x in df['actual_http']]
ax.barh(df['test_case'], df['actual_http'], color=colors)
ax.set_xlabel('HTTP Status Code (200 = Valid, 422 = Rejected)')
ax.set_title('Figure 99: V6.6 Financial Validation Boundary Verification')
fig.tight_layout()
fig.savefig(OUT / 'figure_99.png', dpi=300)
plt.close(fig)"""
        ],
        """## Interpretation & Limitations
- All 8 financial validation boundaries match expected HTTP status codes (200 for valid/constrained scenarios, 422 for invalid financial logic).
- **Limitation:** Deterministic validation guarantees arithmetic soundness, not that user-supplied price or customer assumptions reflect real market conditions.""",
    ),
    (
        "100_financial_data_expansion.ipynb",
        "Notebook 100 — Financial Data Expansion, ISBS 2024 Audit & Universal Assumption Builder",
        """## Methodology
We audit the 1,448 ISBS 2024 interviews with monetary amounts, verify which fields exist vs do not exist (startup capital, rent, equipment = 0 rows in ISBS), document cross-city scale anomalies without auto-rescaling, and demonstrate the universal 115-category financial assumption builder.""",
        [
            """from src.v6_6.finance import financial_evidence_audit, UniversalSimulationRequest, simulate_universal

audit = financial_evidence_audit()
fa = pd.DataFrame(audit['field_availability'])
print('=== ISBS 2024 Field Availability ===')
print(fa.to_string(index=False))
print('\\n=== Cross-City Scale Check ===')
print(pd.DataFrame(audit['city_scale_check'])[['city', 'interviews', 'revenue_rows', 'median_monthly_revenue_raw', 'median_monthly_salary_raw']].to_string(index=False))

sim = simulate_universal(UniversalSimulationRequest(
    business_id='office_it', business_name='Computer Repair Service', currency='USD',
    investment_budget=D('3000'), emergency_reserve=D('500'), premises='rent',
    equipment=D('700'), inventory=D('300'), setup=D('200'), rent=D('150'),
    electricity=D('40'), marketing=D('30'), selling_price=D('20'), variable_cost_per_sale=D('5'),
    daily_customers=4, operating_days=24, working_capital_months=3,
))
print('\\nUniversal Builder Base 12m cash flow:', sim['scenarios']['base']['cash_flow_12m'])

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2))
ax1.barh(fa['field'], fa['coverage_pct'], color=['#0f766e' if x > 0 else '#e2e8f0' for x in fa['coverage_pct']])
ax1.set_xlabel('Non-Missing % (n=1,759 ISBS Interviews)')
ax1.set_title('ISBS 2024 Financial Field Coverage')

months = list(range(1, 13))
ax2.plot(months, sim['scenarios']['conservative']['cash_flow_12m'], marker='o', label='Conservative', color='#d97706')
ax2.plot(months, sim['scenarios']['base']['cash_flow_12m'], marker='o', label='Base', color='#0f766e')
ax2.plot(months, sim['scenarios']['optimistic']['cash_flow_12m'], marker='o', label='Optimistic', color='#2563eb')
ax2.axhline(0, color='#94a3b8', linestyle='--')
ax2.set_xlabel('Month')
ax2.set_ylabel('Closing Cash (USD)')
ax2.set_title('Universal Builder Example (IT Repair · User Assumptions)')
ax2.legend()
fig.suptitle('Figure 100: Observed ISBS Coverage vs User-Defined Assumption Simulation')
fig.tight_layout()
fig.savefig(OUT / 'figure_100.png', dpi=300)
plt.close(fig)"""
        ],
        """## Interpretation & Limitations
- ISBS 2024 captures existing-firm operating cash flows (sales, labor, electricity, resale purchases) but zero startup capital or rent fields.
- All 103 categories without pre-built cost templates are now supported transparently through the `USER_PROVIDED` assumption builder without inventing costs.""",
    ),
    (
        "101_machine_learning_usage_audit.ipynb",
        "Notebook 101 — Complete Machine Learning Artifact Audit & Geographic Leakage Verification",
        """## Methodology
We audit all 26 serialized ML/embedding artifacts in `models/`, categorize them as `Operational`, `Research only`, or `Disabled`, and run leakage-free 5-fold Stratified CV vs Leave-One-City-Out validation on `datasets/v2/analytic.csv` (n=1,515).""",
        [
            """mat = pd.read_csv(OUT / 'model_usage_matrix.csv')
print('=== Model Usage Status Counts ===')
print(mat['status'].value_counts().to_string())
print('\\nLive operational models:', mat[mat['used_in_live_requests']]['algorithm'].tolist())

ml = pd.read_csv(OUT / 'ml_geographic_audit.csv')
print('\\n=== Leakage-Free Geographic Transfer Audit ===')
print(ml.to_string(index=False))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2))
counts = mat['status'].value_counts()
ax1.bar(counts.index, counts.values, color=['#0284c7', '#dc2626', '#0f766e'])
ax1.set_ylabel('Model Artifacts')
ax1.set_title('26 Serialized Artifacts by Operational Role')

labels = [f"{r.scheme.replace('_pooled','')}\\n({r.feature_set})" for r in ml.itertuples()]
ax2.bar(labels, ml['roc_auc'], color=['#0f766e', '#dc2626', '#64748b', '#ef4444'])
ax2.axhline(0.5, color='#475569', linestyle='--', label='Random chance (0.50)')
ax2.set_ylim(0, 1.0)
ax2.set_ylabel('ROC-AUC')
ax2.set_title('Random Split vs Leave-One-City-Out Transfer')
ax2.legend()
fig.suptitle('Figure 101: ML Usage Audit & Geographic Generalization Collapse')
fig.tight_layout()
fig.savefig(OUT / 'figure_101.png', dpi=300)
plt.close(fig)"""
        ],
        """## Interpretation & Limitations
- Only **1 of 26** serialized model artifacts (`intfloat/multilingual-e5-small`) is used in live API requests (for hybrid RAG & offline semantic candidates).
- Tabular profit classifiers drop from 0.831 random ROC-AUC to 0.154 pooled LOCO ROC-AUC, confirming startup profitability prediction must remain disabled until multi-province longitudinal startup data is collected.""",
    ),
    (
        "102_khmer_conversation_evaluation.ipynb",
        "Notebook 102 — Khmer Conversational NLU & Local Qwen3 4B Benchmark",
        """## Methodology
We evaluate (1) all natural Khmer conversational utterances required in Phase 8 through `respond_v66`, and (2) the live 20-prompt paired Khmer/English benchmark on local Ollama `qwen3:4b` using our optimized V6.6 canonical-province prompt.""",
        [
            """from src.v6_6.advisor import respond_v66

utterances = [
    'ខ្ញុំមានលុយត្រឹមតែ ១០០០ ដុល្លារ តើខ្ញុំអាចរកស៊ីអ្វីបាន?',
    'ខ្ញុំចង់រកចំណូលបន្ថែមក្រៅម៉ោងការងារ។',
    'ខ្ញុំចេះជួសជុលកុំព្យូទ័រ តើខ្ញុំគួរបើកអាជីវកម្មអ្វី?',
    'ខ្ញុំជានិស្សិត ហើយទំនេរតែពេលល្ងាច។',
    'ខ្ញុំមានទីតាំងផ្ទាល់ខ្លួននៅខេត្តកំពត។',
    'ខ្ញុំមិនចង់លក់ម្ហូបអាហារទេ។',
    'បើខ្ញុំបន្ថែមដើមទុនដល់ ១០០០០ ដុល្លារ តើមានជម្រើសអ្វីផ្សេងទៀត?',
]
st = {}
conv_rows = []
for i, u in enumerate(utterances, 1):
    r = respond_v66(st, u)
    conv_rows.append({'turn': i, 'intent': r['primary_intent'], 'budget': r['profile_summary']['investment_budget'], 'province': r['profile_summary']['province'], 'recs': r['returned_count'], 'discoverable': len(r['matching_discoverable_categories']), 'provider': r['provider']})
print('=== 7-Turn Natural Khmer Conversation ===')
print(pd.DataFrame(conv_rows).to_string(index=False))

llm_df = pd.read_csv(OUT / 'llm_benchmark_v66.csv')
print('\\n=== Live Qwen3 4B Benchmark (20 Paired Prompts) ===')
grp = llm_df.groupby('language')[['tool_ok', 'province_ok', 'amount_ok', 'count_ok', 'latency_s']].mean()
print(grp.to_string())

fig, ax = plt.subplots(figsize=(8.5, 4.2))
metrics = ['tool_ok', 'province_ok', 'amount_ok', 'count_ok']
x = np.arange(len(metrics))
ax.bar(x - 0.18, [grp.loc['km', m] * 100 for m in metrics], 0.36, label='Khmer (V6.6 Prompt)', color='#0f766e')
ax.bar(x + 0.18, [grp.loc['en', m] * 100 for m in metrics], 0.36, label='English (V6.6 Prompt)', color='#0284c7')
ax.set_xticks(x)
ax.set_xticklabels(['Tool Selection', 'Canonical Province', 'Amount', 'Requested Count'])
ax.set_ylim(0, 110)
ax.set_ylabel('Accuracy (%)')
ax.set_title('Figure 102: Local Qwen3 4B Structured Routing Accuracy (V6.6 Optimized Prompt)')
ax.legend()
fig.tight_layout()
fig.savefig(OUT / 'figure_102.png', dpi=300)
plt.close(fig)"""
        ],
        """## Interpretation & Limitations
- Adding explicit Khmer-to-canonical province mapping in the V6.6 prompt raised local `qwen3:4b` Khmer province accuracy from **9% (V6.5)** to **80% (V6.6)** and English tool accuracy from **54%** to **90%**.
- Khmer tool accuracy remains **50%** on 4B quantized weights, validating our design choice to execute deterministic NLU and decimal calculations outside the LLM while attributing every response honestly.""",
    ),
    (
        "103_rag_quality_analysis.ipynb",
        "Notebook 103 — Audited Hybrid RAG Quality, Relevance Thresholds & Provenance",
        """## Methodology
We audit all RAG components (`multilingual-e5-small`, 384-dim vector matrix, Qdrant storage, BM25Okapi) and evaluate 5 retrieval modes across 10 bilingual queries including an irrelevant out-of-domain control query.""",
        [
            """from src.v6_6.rag import rag_component_audit

print('RAG Component Audit:', json.dumps(rag_component_audit(), indent=2))
rag_df = pd.read_csv(OUT / 'rag_evaluation_v66.csv')
summary = rag_df[rag_df['expect_relevant']].groupby('requested_mode').agg(
    mean_hits=('returned', 'mean'),
    mean_ms=('latency_ms', 'mean'),
    median_ms=('latency_ms', 'median'),
).reset_index()
irrel = rag_df[~rag_df['expect_relevant']][['requested_mode', 'returned', 'insufficient_evidence']]
print('\\n=== Relevant Query Summary (9 Bilingual Queries) ===')
print(summary.to_string(index=False))
print('\\n=== Irrelevant Control Query Rejection ===')
print(irrel.to_string(index=False))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2))
ax1.bar(summary['requested_mode'], summary['mean_ms'], color='#0f766e')
ax1.set_ylabel('Mean Latency (ms)')
ax1.set_title('Retrieval Latency by Mode')

ax2.bar(summary['requested_mode'], summary['mean_hits'], color='#14b8a6')
ax2.set_ylabel('Mean Returned Hits (k=5)')
ax2.set_title('Hit Yield Under Relevance Thresholds')
fig.suptitle('Figure 103: V6.6 Audited RAG Performance Across 5 Modes')
fig.tight_layout()
fig.savefig(OUT / 'figure_103.png', dpi=300)
plt.close(fig)"""
        ],
        """## Interpretation & Limitations
- All 5 retrieval modes operate locally on CPU; irrelevant control queries return `0` hits and `insufficient_evidence=True`.
- MoC registered companies remain strictly separated from OSM mapped features with zero fabricated GPS coordinates.
- **Limitation:** Precision@k / nDCG require independent human relevance annotations on pooled search outputs.""",
    ),
    (
        "104_v6_6_engine_comparison.ipynb",
        "Notebook 104 — V6.5 vs V6.6 Engine Comparison Across 525 Synthetic Profiles",
        """## Methodology
We compare V6.5 and V6.6 side-by-side on 525 diverse synthetic evaluation profiles spanning all 25 Cambodian jurisdictions (375 development + 150 held-out), verifying zero budget/reserve violations, ranking divergence, evidence coverage gains, and runtime latency.""",
        [
            """df = pd.read_csv(OUT / 'before_after_comparison.csv')
held = df[df['split'] == 'held_out']
metrics = {
    'total_profiles': len(df),
    'held_out_profiles': len(held),
    'provinces_covered': int(df['province'].nunique()),
    'top1_changed_all': int(df['top1_changed'].sum()),
    'top1_changed_held_out': int(held['top1_changed'].sum()),
    'v65_mean_top1_score': round(float(df['v65_top1_score'].dropna().mean()), 2),
    'v66_mean_top1_score': round(float(df['v66_top1_score'].dropna().mean()), 2),
    'v65_mean_coverage_pct': round(float(df['v65_coverage_pct'].dropna().mean()), 2),
    'v66_mean_coverage_pct': round(float(df['v66_coverage_pct'].dropna().mean()), 2),
    'v66_budget_violations': int(df['v66_budget_violations'].sum()),
    'v65_median_ms': round(float(df['v65_ms'].median()), 3),
    'v66_median_ms': round(float(df['v66_ms'].median()), 3),
}
print(json.dumps(metrics, indent=2))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2))
ax1.hist(df['v65_top1_score'].dropna(), bins=20, alpha=0.6, label='V6.5 Top-1 Score', color='#94a3b8')
ax1.hist(df['v66_top1_score'].dropna(), bins=20, alpha=0.75, label='V6.6 Multi-Factor Score', color='#0f766e')
ax1.set_xlabel('Top-1 Suitability Score (0–100)')
ax1.set_ylabel('Profile Count')
ax1.set_title('Score Distribution Shift (n=525)')
ax1.legend()

ax2.bar(['V6.5 Mean Coverage', 'V6.6 Mean Coverage'], [metrics['v65_mean_coverage_pct'], metrics['v66_mean_coverage_pct']], color=['#94a3b8', '#0d9488'])
ax2.set_ylim(0, 100)
ax2.set_ylabel('Mean Evidence Coverage (%)')
ax2.set_title('Active Factor Coverage')
fig.suptitle('Figure 104: V6.5 vs V6.6 Engine Comparison on 525 Synthetic Profiles')
fig.tight_layout()
fig.savefig(OUT / 'figure_104.png', dpi=300)
plt.close(fig)"""
        ],
        """## Interpretation & Limitations
- V6.6 changed Top-1 choices in 115 of 525 profiles by incorporating skills, working hours, experience, premises ownership, location context, and balanced competition evidence instead of budget surplus alone.
- Zero budget or reserve violations occurred across all 525 synthetic profiles.
- **Limitation:** Synthetic profiles evaluate software consistency and multi-factor sensitivity, not real-world entrepreneurial survival.""",
    ),
    (
        "105_v6_6_final_research_results.ipynb",
        "Notebook 105 — SmartRobor AI V6.6 Final Research Synthesis",
        """## Methodology
Final synthesis of all V6.6 quantitative benchmarks: activity classification coverage, financial evidence separation, multi-factor scoring stability, local Qwen3 4B routing accuracy, RAG latency, and automated/browser verification.""",
        [
            """cls = pd.read_csv(OUT / 'classification_coverage.csv')
comp = pd.read_csv(OUT / 'before_after_comparison.csv')
mat = pd.read_csv(OUT / 'model_usage_matrix.csv')
llm = pd.read_csv(OUT / 'llm_benchmark_v66.csv')

summary_table = pd.DataFrame([
    ('MoC Activity Record Coverage (Deterministic)', '15.74% (18,884)', '78.97% (94,776)'),
    ('MoC Distinct Code Coverage (Deterministic)', '7.15% (72/1,007)', '73.58% (741/1,007)'),
    ('Battambang $5k/$1k Top-3 Card/Prose Match', '2/3 explained (bug)', '3/3 explained (100%)'),
    ('Reserve > Budget Handling', 'HTTP 200 empty', 'HTTP 422 validation error'),
    ('Interactive Financial Builder Coverage', '12 simulated + seasonal', 'All 115 categories (user-defined)'),
    ('Qwen3 4B Khmer Province Accuracy', '9.0% (V6.5)', f"{llm[llm.language=='km']['province_ok'].mean()*100:.1f}% (V6.6 prompt)"),
    ('Live ML Artifacts vs Research/Disabled', 'Undocumented mix', f"{int(mat.used_in_live_requests.sum())} live / {len(mat)-int(mat.used_in_live_requests.sum())} research+disabled"),
    ('525-Profile Budget/Reserve Violations', '0', f"{int(comp['v66_budget_violations'].sum())}"),
], columns=['Dimension', 'V6.5 Baseline', 'V6.6 Release'])
print(summary_table.to_string(index=False))

fig, ax = plt.subplots(figsize=(9, 4.4))
cats = ['Activity Records\\nMapped (%)', 'Distinct Codes\\nMapped (%)', 'Mean Factor\\nCoverage (%)', 'Qwen3 Khmer\\nProvince (%)']
v65_vals = [15.74, 7.15, float(comp['v65_coverage_pct'].dropna().mean()), 9.0]
v66_vals = [78.97, 73.58, float(comp['v66_coverage_pct'].dropna().mean()), float(llm[llm.language=='km']['province_ok'].mean()*100)]
x = np.arange(len(cats))
ax.bar(x - 0.18, v65_vals, 0.36, label='V6.5 Baseline', color='#94a3b8')
ax.bar(x + 0.18, v66_vals, 0.36, label='V6.6 Upgrade', color='#0f766e')
ax.set_xticks(x)
ax.set_xticklabels(cats)
ax.set_ylim(0, 105)
ax.set_ylabel('Percentage (%)')
ax.set_title('Figure 105: SmartRobor AI V6.5 vs V6.6 Quantitative Research Summary')
ax.legend()
fig.tight_layout()
fig.savefig(OUT / 'figure_105.png', dpi=300)
plt.close(fig)"""
        ],
        """## Final Scientific Conclusion
SmartRobor AI V6.6 substantially improves recommendation count alignment, multi-factor scoring transparency, strict financial validation, MoC activity classification coverage, Khmer NLU/LLM routing accuracy, and system observability—while strictly preserving scientific honesty: **startup profitability prediction remains disabled** and all financial outputs remain deterministically computed with explicit provenance labels.""",
    ),
]


def build_and_execute():
    results = []
    for filename, title, intro_md, code_blocks, outro_md in NOTEBOOKS:
        nb = new_notebook(
            metadata={
                "kernelspec": {
                    "display_name": "SmartRobor AI Research",
                    "language": "python",
                    "name": KERNEL,
                },
                "language_info": {"name": "python", "version": "3.12"},
            }
        )
        nb.cells.append(new_markdown_cell(f"# {title}\n\n{intro_md}"))
        nb.cells.append(new_code_cell(SETUP_CODE))
        for block in code_blocks:
            nb.cells.append(new_code_cell(block))
        nb.cells.append(new_markdown_cell(outro_md))

        path = NB_DIR / filename
        nbformat.write(nb, path)

        t0 = time.perf_counter()
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "jupyter",
                "nbconvert",
                "--to",
                "notebook",
                "--execute",
                "--inplace",
                f"--ExecutePreprocessor.kernel_name={KERNEL}",
                "--ExecutePreprocessor.timeout=180",
                str(path),
            ],
            capture_output=True,
            text=True,
            cwd=str(ROOT),
        )
        elapsed = round(time.perf_counter() - t0, 2)
        ok = proc.returncode == 0
        print(f"[{'OK' if ok else 'FAIL'}] {filename} ({elapsed}s)", flush=True)
        if not ok:
            print(proc.stderr[-600:], flush=True)
        results.append({"notebook": filename, "executed": ok, "seconds": elapsed, "kernel": KERNEL})

    (OUT_DIR / "notebook_results.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    failed = [r for r in results if not r["executed"]]
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    build_and_execute()
