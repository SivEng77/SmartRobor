# SmartRobor AI V6.6 — Business Activity Classification Methodology

## 1. Root Cause of the 101,125 Unclassified Activity Records

Audit of `datasets/v4/directory.sqlite` (`activities` table: **120,009 records** across **1,007 distinct codes** — 216 three-digit and 791 five-digit CSIC/ISIC Rev.4 codes) showed that V6.5 mapped only **10 three-digit prefixes** (`561, 563, 551, 452, 471, 620, 477, 862, 472, 681`), leaving **935 codes (101,125 records; 84.26%)** unclassified—including Wholesale (Division 46: 32,772 rows), Construction (Divisions 41–43: 9,620 rows), Transport/Logistics (Divisions 49–52: 6,878 rows), Real Estate (`682`), Manufacturing (Divisions 10–33), Education (Division 85), Agriculture (Divisions 01–03), and Travel (`791`).

## 2. Hierarchical V6.6 Classification Pipeline (`src/v6_6/classification.py`)

Original MoC activity records are **never altered**. Every distinct code is classified through ordered stages:

1. **`EXACT_CODE`** — Official verified UN ISIC Rev.4 / NIS Cambodia CSIC 5-digit overrides and 3-digit parent mappings (excluding highly polymorphic 3-digit codes with ≥12 distinct descriptions, which route to `MANUAL_REVIEW`).
2. **`RULE_BASED`** — Normalized Khmer & English text matching (stripping `\u200b` zero-width spaces and trailing footnote numerals like `(១)`, `(២)`) + verified bilingual keyword/synonym rules.
3. **`SEMANTIC_CANDIDATE`** — Local `intfloat/multilingual-e5-small` cosine similarity ≥ `0.86` against taxonomy labels. **Never auto-accepted into verified mappings.**
4. **`MANUAL_REVIEW`** — Polymorphic 3-digit codes or borderline semantic candidates (`0.835 <= sim < 0.86`).
5. **`UNCLASSIFIED`** — Below strict semantic threshold (`< 0.835`).
6. **`VERIFIED`** — Authorized researcher approval or correction persisted in SQLite (`judgments` table, `kind='mapping_v66'`) via `POST /api/v6_6/categories/classification/review` (requires `X-Research-Token`).

## 3. Before vs After Coverage

| Metric | V6.5 Baseline | V6.6 Deterministic (`EXACT_CODE` + `RULE_BASED`) | V6.6 Pending Human Review (`SEMANTIC_CANDIDATE` + `MANUAL_REVIEW`) | V6.6 Unclassified |
|---|---:|---:|---:|---:|
| Distinct Codes (of 1,007) | 72 (7.15%) | **741 (73.58%)** | 265 (26.32%) | 1 (0.10%) |
| Activity Records (of 120,009) | 18,884 (15.74%) | **94,776 (78.97%)** | 25,197 (20.99%) | 36 (0.03%) |

**Accuracy honesty:** True precision/accuracy is reported **only** against independently reviewed ground truth (`0` pre-reviewed baseline codes prior to researcher sign-off). Semantic candidates are never silently promoted.
