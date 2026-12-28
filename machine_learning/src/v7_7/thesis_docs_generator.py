"""Thesis Human Evaluation Documentation, Editable Word (.docx) & Pilot Package Generator (V7.7.2).

Generates directly from single-source-of-truth V7.7.2 config, questionnaire v3, and scenario definitions:
  - Updates all 15 Markdown documents under docs/thesis/human_evaluation/
  - Updates all 6 editable Word (.docx) documents
  - Generates QUESTIONNAIRE_REVIEW_MATRIX.xlsx (37-question V7.7.2 review workbook)

Academic integrity guarantees:
  - Zero preselected positive ratings across participant, expert, and Khmer review forms.
  - Strict 5-state missing-response separation (ANSWERED, NOT_APPLICABLE, UNANSWERED, SKIPPED_BY_PARTICIPANT, NOT_PRESENTED).
  - Uses ONLY user-provided draft values (Namchheav, ACLEDA University of Business,
    Business Information Technology and Financial Technology) clearly labeled as draft.
  - NEVER invents full legal names, student IDs, supervisor names, contact emails, approval numbers, or dates.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import openpyxl
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.shared import Inches, Pt, RGBColor
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from src.directory import ROOT
from src.v7_7 import QUESTIONNAIRE_VERSION, VERSION, load_v77_config
from src.v7_7.questionnaire import (
    EXPERT_RELEVANCE_SCALE,
    INSTRUMENT_STATUS,
    INSTRUMENT_VERSION,
    KHMER_ISSUE_FLAGS,
    KHMER_REVIEW_CRITERIA,
    LIKERT_SCALE_LABELS,
    OPEN_FEEDBACK_QUESTIONS,
    QUESTIONNAIRE_SECTIONS,
    build_questionnaire_review_matrix,
    build_variable_dictionary,
)
from src.v7_7.scenario_service import STANDARDIZED_SCENARIOS

DOCS_DIR = ROOT / "docs" / "thesis" / "human_evaluation"


def _val_or_pending(val: Any, label: str = "Pending confirmation") -> str:
    s = str(val or "").strip()
    return s if s else f"[{label}]"


def _meta_block(cfg: dict[str, Any]) -> str:
    m = cfg["researcher_metadata"]
    return (
        f"- **Project:** SmartRobor AI (`V{VERSION}` · Questionnaire `{QUESTIONNAIRE_VERSION}`)\n"
        f"- **Study Code:** `{cfg['study_code']}`\n"
        f"- **Researcher (Draft):** {_val_or_pending(m.get('researcher_name'))} *(confirm full legal name prior to REAL study)*\n"
        f"- **University (Draft):** {_val_or_pending(m.get('university_name'))}\n"
        f"- **Research Fields / Program (Draft):** {_val_or_pending(m.get('academic_program'))}\n"
        f"- **Faculty / Department:** {_val_or_pending(m.get('faculty_name'))} / {_val_or_pending(m.get('department_name'))}\n"
        f"- **Thesis Supervisor:** {_val_or_pending(m.get('supervisor_name'), 'Pending supervisor name')}\n"
        f"- **Academic Contact Email:** {_val_or_pending(m.get('contact_info'), 'Pending official academic email')}\n"
        f"- **Academic Year:** {_val_or_pending(m.get('academic_year'), 'Pending academic year')}\n"
        f"- **Approval Status:** `{m.get('ethics_review_status', 'PENDING_SUPERVISOR_REVIEW')}` (Ref: {_val_or_pending(m.get('approval_reference'), 'Not yet issued')})\n"
        f"- **Evaluation Mode & Real Data Status:** Default `TEST` · `REAL participants = 0` (`NOT_STARTED`)\n"
    )


def _write_md(path: Path, text: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8")
    return str(path)


def _setup_docx(font_name: str = "Calibri") -> Document:
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)
    normal = doc.styles["Normal"]
    normal.font.name = font_name
    normal.font.size = Pt(10.5)
    return doc


def _add_heading(doc: Document, text: str, level: int = 1, color: tuple[int, int, int] = (15, 118, 110)):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(*color)
    return h


def generate_all_thesis_docs(out_dir: Path | None = None) -> dict[str, list[str]]:
    target = out_dir or DOCS_DIR
    target.mkdir(parents=True, exist_ok=True)
    cfg = load_v77_config()
    meta = cfg["researcher_metadata"]
    plan = cfg["recruitment_plan"]

    md_files: list[str] = []

    # 1. HUMAN_EVALUATION_PROTOCOL.md
    md_files.append(_write_md(target / "HUMAN_EVALUATION_PROTOCOL.md", f"""
# SmartRobor AI V{VERSION} — Controlled Human Evaluation Protocol

{_meta_block(cfg)}

## 1. Study Purpose
{meta['research_purpose_en']}

## 2. Ethical Boundaries & Pseudonymous Privacy
- **Academic Prototype Disclaimer:** SmartRobor AI is a research prototype using simulated Cambodian financial benchmarks. **Startup profitability ML prediction remains disabled**, and scores are never probabilities of profit.
- **Consenting Adults Only (18+):** Consent checkboxes are never preselected. Underage or declining users exit cleanly with zero evaluation responses stored.
- **Pseudonymous Participation:** Participants receive a pseudonymous ID (`P-*`), a private Resume Credential (`RSM-*`), and a private Withdrawal Code (`WDR-*`) displayed immediately after informed consent on Screen 04. No names, personal emails, phone numbers, national IDs, or exact addresses are collected.
- **Conversation Logging OFF by Default:** Raw chat text is **not** recorded in the evaluation database unless the participant explicitly opts into the separate optional conversation-recording consent checkbox.
- **Mode Isolation & REAL Gate:** `TEST`, `PILOT`, and `REAL` records are strictly isolated in `.workbook/v7_7/evaluation.sqlite`. Activating `REAL` mode is blocked programmatically until all mandatory researcher metadata fields and explicit supervisor/institutional approval status are complete.

## 3. 14-Screen Participant Workflow (10–20 Minutes)
1. **Screen 01 (Welcome):** Start New Evaluation, Continue Previous Evaluation (secure recovery), Research Information, Withdraw Participation, Khmer/English switcher.
2. **Screen 02 (Research Information):** University, researcher draft details, study purpose, confidentiality, rights.
3. **Screen 03 (Informed Consent):** Four unchecked mandatory boxes + optional conversation-logging toggle + Accept/Decline.
4. **Screen 04 (Private Participation Receipt):** Displays `P-*`, `RSM-*`, `WDR-*` immediately after consent with Show/Hide, Copy, `.txt` Receipt Download, and Clear from Screen.
5. **Screen 05 (Participant Profile):** Optional non-identifying category, age band, business/AI experience, language, optional province.
6. **Screen 06 (Evaluation Instructions):** 3–4 balanced scenarios preview + 1–5 / NA rating guide.
7. **Screen 07 (AI Testing Workspace):** Embedded SmartRobor AI chat, Complete / Unable to Complete / Report a Problem controls.
8. **Screen 08 (Business Recommendations):** Live recommendation cards + relevance/budget/realism/clarity ratings.
9. **Screen 09 (Financial Evaluation):** Budget/reserve/currency summary + clarity/realism/risk ratings.
10. **Screen 10 (Khmer Language Evaluation):** 5 focused dimensions (Naturalness, Clarity, Grammar, Vocabulary, Contextual Understanding).
11. **Screen 11 (Structured Questionnaire):** 8 constructs, 31 single-focused Likert (1–5 + NA) items (`{QUESTIONNAIRE_VERSION}`).
12. **Screen 12 (General Feedback):** 6 optional qualitative prompts (`FB1`–`FB6`).
13. **Screen 13 (Review Responses):** Section completion summary, missing-item check, Jump-to-Edit buttons, final submit.
14. **Screen 14 (Submission Confirmation):** Confirmation, receipt download, and Shared-Device Exit button.

## 4. Standardized 12-Scenario Bank
| Code | Category | Difficulty | Scenario Title (EN) |
|---|---|---|---|
""" + "\n".join(f"| `{s['scenario_code']}` | {s['category']} | {s['difficulty']} | {s['title_en']} |" for s in STANDARDIZED_SCENARIOS)))

    # 2. RESEARCH_FRAMEWORK.md
    md_files.append(_write_md(target / "RESEARCH_FRAMEWORK.md", f"""
# SmartRobor AI V{VERSION} — Academic Research Framework

{_meta_block(cfg)}

## 1. Theoretical Foundations
The versioned bilingual instrument (`{INSTRUMENT_VERSION}`, status: `{INSTRUMENT_STATUS}`) adapts established IS & HCI frameworks:
- **Davis, F. D. (1989).** *Perceived usefulness, perceived ease of use, and user acceptance of information technology.* MIS Quarterly, 13(3), 319–340.
- **DeLone, W. H., & McLean, E. R. (2003).** *The DeLone and McLean Model of Information Systems Success: A Ten-Year Update.* Journal of Management Information Systems, 19(4), 9–30.
- **Brooke, J. (1996); Cronbach, L. J. (1951); Cohen, J. (1968); Järvelin, K., & Kekäläinen, J. (2002); Krippendorff, K. (2011).**

## 2. Eight Evaluation Constructs (31 Single-Focused Likert Items)
| Section | Construct | Title (EN) | Items | Focus |
|---|---|---|---|---|
""" + "\n".join(
        f"| {s['section_code']} | `{s['construct_code']}` | {s['title_en']} | {len(s['questions'])} ({s['questions'][0]['item_code']}–{s['questions'][-1]['item_code']}) | {s['description_en']} |"
        for s in QUESTIONNAIRE_SECTIONS
    ) + """

## 3. Methodological Distinctions
- **Task Completion vs. Algorithmic Correctness:** Logged task completion measures whether a participant completed an assigned scenario, which is separate from deterministic financial/algorithmic accuracy verified via automated tests.
- **Participant Perception vs. Calculation Accuracy:** Likert financial ratings (`FD1`–`FD4`) measure perceived clarity and usefulness, distinct from Python `Decimal` verification.
- **Pilot vs. Main Study:** `PILOT` (5–10 participants) refines wording and usability and is **never** pooled into `REAL` thesis results.
"""))

    # 3. PARTICIPANT_INFORMATION.md
    md_files.append(_write_md(target / "PARTICIPANT_INFORMATION.md", f"""
# Participant Information Sheet / ព័ត៌មានអំពីការស្រាវជ្រាវ (Bilingual)

{_meta_block(cfg)}

## English Summary
- **Purpose:** {meta['research_purpose_en']}
- **Activities & Duration:** Test SmartRobor AI on 3 realistic Cambodian business scenarios and complete a bilingual rating questionnaire ({meta['expected_duration_en']}).
- **Pseudonymous Confidentiality:** No name, email, phone number, or national ID is collected. You receive a pseudonymous Participant ID (`P-*`), a private Resume Credential (`RSM-*`), and a private Withdrawal Code (`WDR-*`) immediately after informed consent.
- **Voluntary Participation & Withdrawal:** You may decline, pause and resume later, or withdraw an incomplete or completed evaluation at any time. Withdrawn individual records are permanently deleted from the active evaluation database and excluded from future statistics/exports; previously published irreversible aggregate summaries cannot be retroactively altered.
- **Prototype Notice:** SmartRobor AI is an academic prototype using simulated financial estimates and does not guarantee business profitability.

---

## សេចក្តីសង្ខេបជាភាសាខ្មែរ
- **គោលបំណង៖** {meta['research_purpose_km']}
- **សកម្មភាព និងរយៈពេល៖** សាកល្បងប្រើ SmartRobor AI លើស្ថានភាពអាជីវកម្មកម្ពុជា ៣ ករណី និងឆ្លើយកម្រងសំណួរវាយតម្លៃ ({meta['expected_duration_km']})។
- **ភាពឯកជនបែបអនាមិកក្លែងកាយ៖** ប្រព័ន្ធមិនប្រមូលឈ្មោះ អ៊ីមែល លេខទូរស័ព្ទ ឬអត្តសញ្ញាណប័ណ្ណទេ។ ក្រោយការយល់ព្រម អ្នកនឹងទទួលបានលេខសម្គាល់ (`P-*`) លេខកូដបន្ត (`RSM-*`) និងលេខកូដដកខ្លួន (`WDR-*`)។
- **ការចូលរួមដោយស្ម័គ្រចិត្ត និងការដកខ្លួន៖** អ្នកអាចបដិសេធ ផ្អាករួចបន្តនៅពេលក្រោយ ឬដកខ្លួនចេញនៅពេលណាក៏បាន។ ចម្លើយរបស់អ្នកនឹងត្រូវលុបចេញពីទិន្នន័យសកម្ម ប៉ុន្តែរបាយការណ៍សង្ខេបដែលបានបោះពុម្ពរួចមិនអាចកែប្រែថយក្រោយបានទេ។
"""))

    # 4. INFORMED_CONSENT_KH_EN.md
    md_files.append(_write_md(target / "INFORMED_CONSENT_KH_EN.md", f"""
# Informed Consent Form / ការយល់ព្រមចូលរួមក្នុងការស្រាវជ្រាវ (Bilingual)

{_meta_block(cfg)}

## Mandatory Consent Statements (Unchecked by Default — All 4 Required)
1. **Adult Eligibility (18+):**
   - KM: ខ្ញុំបញ្ជាក់ថាខ្ញុំមានអាយុចាប់ពី ១៨ ឆ្នាំឡើងទៅ។
   - EN: I confirm that I am 18 years of age or older.
2. **Research Purpose & Pseudonymous Confidentiality:**
   - KM: ខ្ញុំបានអាន និងយល់ពីគោលបំណងស្រាវជ្រាវ និងការរក្សាភាពឯកជនបែបអនាមិកក្លែងកាយ (មិនប្រមូលឈ្មោះ អ៊ីមែល ឬលេខទូរស័ព្ទ)។
   - EN: I have read and understood the research purpose and pseudonymous confidentiality rules.
3. **Voluntary Participation & Withdrawal Rights:**
   - KM: ខ្ញុំយល់ថាការចូលរួមគឺស្ម័គ្រចិត្ត ហើយខ្ញុំអាចបដិសេធ ឬដកខ្លួននៅពេលណាក៏បានដោយប្រើលេខកូដដកខ្លួនផ្ទាល់ខ្លួន។
   - EN: I understand participation is voluntary and I may decline or withdraw at any time using my private withdrawal code (with transparent limitation regarding pre-published irreversible aggregates).
4. **Academic Prototype Limitations:**
   - KM: ខ្ញុំយល់ថា SmartRobor AI ជាប្រព័ន្ធគំរូស្រាវជ្រាវសិក្សា ប្រើការប៉ាន់ស្មានសាកល្បង និងមិនធានាប្រាក់ចំណេញទេ។
   - EN: I understand SmartRobor AI is an academic prototype using simulated estimates, with profitability ML disabled, and does not guarantee profit.

## Separate Optional Consent (Default: OFF)
- KM: (មិនតម្រូវឱ្យបំពេញ — លំនាំដើមបិទ) ខ្ញុំយល់ព្រមបន្ថែមឱ្យរក្សាទុកអត្ថបទសន្ទនាសាកល្បងសម្រាប់វិភាគកំហុសភាសាខ្មែរ។
- EN: (Optional — Default OFF) I separately consent to recording my test chat messages for Khmer NLP analysis.
"""))

    # 5. QUESTIONNAIRE_KH_EN.md
    q_lines = [f"# Bilingual Evaluation Questionnaire ({INSTRUMENT_VERSION})\n", _meta_block(cfg)]
    q_lines.append(f"> **Review Status:** `{INSTRUMENT_STATUS}` — Updated from `{cfg['previous_version']}` to remove double-barreled wording and refine Cambodian Khmer phrasing while preserving all 37 question IDs (`PU1–OS3`, `FB1–FB6`). Native Khmer human review is still pending.\n")
    q_lines.append("## Five-Point Rating Scale + Not Applicable\n| Code | English | Khmer |\n|---|---|---|")
    for s in LIKERT_SCALE_LABELS:
        q_lines.append(f"| `{s['code']}` | {s['label_en']} | {s['label_km']} |")
    for sec in QUESTIONNAIRE_SECTIONS:
        q_lines.append(f"\n## Section {sec['section_code']} ({sec['construct_code']}): {sec['title_en']} / {sec['title_km']}\n")
        q_lines.append("| Item | English Statement | Khmer Statement |\n|---|---|---|")
        for q in sec["questions"]:
            q_lines.append(f"| `{q['item_code']}` | {q['text_en']} | {q['text_km']} |")
    q_lines.append("\n## Open-Ended Qualitative Questions (មិនតម្រូវឱ្យបំពេញ / Optional)\n")
    for fb in OPEN_FEEDBACK_QUESTIONS:
        q_lines.append(f"- **{fb['code']}**: {fb['prompt_en']}  \n  *KM:* {fb['prompt_km']}")
    md_files.append(_write_md(target / "QUESTIONNAIRE_KH_EN.md", "\n".join(q_lines)))

    # 6. EXPERT_EVALUATION_GUIDE.md
    md_files.append(_write_md(target / "EXPERT_EVALUATION_GUIDE.md", f"""
# Blinded Expert Recommendation Evaluation Guide

{_meta_block(cfg)}

## Single-Blind Design & Scale (0–3)
Experts evaluate a randomized pool of 8 businesses (AI Top-5 + at least 3 non-recommended catalog controls) with AI ranks and scores hidden.
| Score | English | Khmer |
|---|---|---|
""" + "\n".join(f"| `{r['value']}` | {r['label_en']} | {r['label_km']} |" for r in EXPERT_RELEVANCE_SCALE) + """

Metrics computed server-side: `Precision@5`, `NDCG@5`, `Hit@5`, `Pool Recall@5`, quadratic weighted Cohen's kappa, and interval Krippendorff's alpha.
"""))

    # 7. KHMER_LANGUAGE_REVIEW_GUIDE.md
    md_files.append(_write_md(target / "KHMER_LANGUAGE_REVIEW_GUIDE.md", f"""
# Khmer Language Specialist Review Guide

{_meta_block(cfg)}

> **Notice:** Independent native Khmer linguistic validation has **NOT** yet been completed. All V7.7.2 translations start with neutral unselected dropdowns and are prepared for native reviewer sign-off.

## 9 Linguistic Criteria (1–5 + NA)
| Code | English | Khmer |
|---|---|---|
""" + "\n".join(f"| `{c['code']}` | {c['label_en']} | {c['label_km']} |" for c in KHMER_REVIEW_CRITERIA) + """

## 7 Standardized Issue Flags
| Flag | English | Khmer |
|---|---|---|
""" + "\n".join(f"| `{f['code']}` | {f['label_en']} | {f['label_km']} |" for f in KHMER_ISSUE_FLAGS)))

    # 8. PARTICIPANT_RECRUITMENT_PLAN.md
    md_files.append(_write_md(target / "PARTICIPANT_RECRUITMENT_PLAN.md", f"""
# Configurable Participant Recruitment Plan (Preliminary Draft)

{_meta_block(cfg)}

> `{plan['note']}`

| Participant Category | Preliminary Target |
|---|---|
| University Students | {plan['targets']['university_student']} |
| Potential Entrepreneurs | {plan['targets']['potential_entrepreneur']} |
| Existing Business Owners | {plan['targets']['existing_business_owner']} |
| Business & Financial Experts | {plan['targets']['business_financial_expert']} |
| IT & AI Specialists | {plan['targets']['it_ai_specialist']} |
| **Total Preliminary Target** | **{plan['total_target']}** *(Separate Pilot: {plan['pilot_target_min']}–{plan['pilot_target_max']})* |

## Draft Recruitment Invitation (Pending Supervisor Approval — Do NOT Send Yet)
- **EN:** "You are invited to participate voluntarily in an academic usability evaluation of SmartRobor AI (10–20 minutes, adults 18+, pseudonymous, no personal identifiers collected). Participation is completely optional and does not affect academic grades."
- **KM:** "សូមអញ្ជើញចូលរួមដោយស្ម័គ្រចិត្តក្នុងការវាយតម្លៃសិក្សាអំពីប្រព័ន្ធគំរូ SmartRobor AI (រយៈពេល ១០–២០ នាទី សម្រាប់អាយុ ១៨ ឆ្នាំឡើងទៅ មិនប្រមូលព័ត៌មានផ្ទាល់ខ្លួន និងមិនប៉ះពាល់ដល់ពិន្ទុសិក្សាទេ)។"
"""))

    # 9. PILOT_STUDY_GUIDE.md
    md_files.append(_write_md(target / "PILOT_STUDY_GUIDE.md", f"""
# Controlled Pilot Study Guide (`PILOT` Mode: 5–10 Participants)

{_meta_block(cfg)}

## Objectives
1. Identify confusing questionnaire wording or unnatural Khmer phrasing.
2. Measure realistic completion duration (target 10–20 minutes).
3. Test mobile usability across real participant smartphones (distinct from emulated browser viewports).
4. Verify session recovery, withdrawal flow, AI recommendations, and financial explanation clarity.
5. Keep all `PILOT` data strictly separate from `REAL` thesis statistics.

## Activation Procedure (After Supervisor Approval Only)
1. Set `SMARTROBOR_EVAL_ADMIN_TOKEN` in environment and open `/evaluation/admin`.
2. Verify Researcher Configuration under **Study Settings**.
3. Switch mode from `TEST` to `PILOT` using `ACTIVATE PILOT` and an audit reason.
4. Conduct 5–10 supervised sessions using `PILOT_OBSERVATION_FORM.docx` and `PILOT_RESEARCHER_CHECKLIST.md`.
5. Export `PILOT` summary, refine wording if required (bumping questionnaire version), and keep `PILOT` separate from `REAL`.
"""))

    # 10. DATA_MANAGEMENT_PLAN.md
    md_files.append(_write_md(target / "DATA_MANAGEMENT_PLAN.md", f"""
# Data Management, Privacy & Retention Procedure (V{VERSION})

{_meta_block(cfg)}

## 1. Pseudonymous Privacy & Data Minimization
- **No direct PII columns** exist in `.workbook/v7_7/evaluation.sqlite` (no full names, emails, phone numbers, national IDs, bank accounts, exact household finances, or residential addresses).
- Because linkable pseudonymous IDs (`P-*`), timestamps, and optional transcripts may exist, documentation accurately describes participation as **pseudonymous** rather than claiming absolute irreversibility.
- **Transcript Consent:** Disabled by default (`consent_conversation_logging = 0`). When declined, zero raw chat messages are stored in `evaluation_events` or server logs.
- **Credential Hygiene:** Withdrawal codes (`WDR-*`) and resume credentials (`RSM-*`) are stored only as per-record salted SHA-256 hashes, never placed in URLs, logs, `localStorage`, or exports. Admin tokens live only in process environment (`SMARTROBOR_EVAL_ADMIN_TOKEN`) and volatile browser page memory.
- **Local AI Only:** No participant evaluation data is transmitted to external cloud AI providers; inference runs strictly on local FastAPI + optional local Ollama `qwen3:4b`.

## 2. Retention & Deletion Procedure
- **Retention Period:** {meta['data_retention_period']}
- **Participant Withdrawal:** Supported for both incomplete and submitted evaluations via `POST /api/v7_7/withdraw` (purges responses, tasks, judgments, feedback, and AI interaction events; retains only minimal non-identifying audit timestamp).
- **Spreadsheet & Small-Cell Safety:** Formula injection characters (`=,+,-,@`) are escaped; free-text PII patterns are redacted; demographic cells `0 < n < 5` are suppressed as `"<5"`.
"""))

    # 11. STATISTICAL_ANALYSIS_PLAN.md
    md_files.append(_write_md(target / "STATISTICAL_ANALYSIS_PLAN.md", f"""
# Statistical Analysis Plan (V{VERSION})

{_meta_block(cfg)}

## Standardized Reporting States
All statistical modules report explicit states: `NOT_STARTED`, `INSUFFICIENT_DATA`, `NOT_APPLICABLE`, `NOT_EVALUATED`, or `AVAILABLE`.
- **Mode Isolation:** Primary thesis statistics run strictly on `study_mode = 'REAL'` and `status = 'SUBMITTED'`, excluding `TEST`, `PILOT`, `DECLINED`, and `WITHDRAWN`.
- **Questionnaire Versioning:** `questionnaire_versions_observed` is tracked explicitly so responses across different instrument versions are flagged before pooling.
- **5-State Missing-Response Policy & SPSS Codes:** Only explicit 1–5 numerical answers (`ANSWERED`) enter means, medians, sample SD (`ddof=1`), IQR, 95% CIs (bootstrap for $n \\ge 5$, Student-$t$ for $2 \\le n < 5$), and Cronbach's alpha. `NOT_APPLICABLE` (`-98` in SPSS), `UNANSWERED` / `SKIPPED_BY_PARTICIPANT` (`-99` in SPSS), and `NOT_PRESENTED` (`-97` in SPSS) are preserved separately and never coerced to `0` or merged together.
- **Construct Minimum-Items Rule:** A participant's construct composite mean requires at least $\\max(2, \\lceil k/2 \\rceil)$ valid numeric responses out of $k$ items in that construct; otherwise it is excluded from that construct's aggregate.
- **Expert IR Unjudged Exclusion:** Explicit `0` (`Irrelevant`) is preserved distinctly from `NULL` (`Unjudged` / `UNANSWERED`). Unjudged candidates are excluded from `Precision@5` and `NDCG@5`, and expert `evaluation_coverage_pct` is reported separately.
- **Internal Consistency:** Separate per-construct Cronbach's alpha, corrected item-total correlation, alpha-if-deleted, and bootstrap 95% CI (reporting `INSUFFICIENT_DATA` if $n < 5$ or variance $= 0$).
- **Nonparametric & Expert IR:** Exploratory Spearman $\\rho$, Kruskal-Wallis $H$ ($\\varepsilon^2$), `Precision@5`, `NDCG@5`, `Hit@5`, `Pool Recall@5`, quadratic weighted Cohen's kappa, and interval Krippendorff's alpha.
"""))

    # 12. VARIABLE_DICTIONARY.md
    vdict = build_variable_dictionary()
    vd_lines = [
        f"# Evaluation Dataset Variable Dictionary (V{VERSION} · {QUESTIONNAIRE_VERSION})\n",
        _meta_block(cfg),
        "| Variable | Type | Measure | Section | Label (EN) | Label (KM) | Values | Missing |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in vdict:
        vd_lines.append(
            f"| `{row['variable']}` | {row['type']} | {row['measure']} | {row['section']} | {row['label_en']} | {row['label_km']} | {row['values']} | `{row['missing']}` |"
        )
    md_files.append(_write_md(target / "VARIABLE_DICTIONARY.md", "\n".join(vd_lines)))

    # 13. PILOT_RESEARCHER_CHECKLIST.md (Phase 15 & 16)
    md_files.append(_write_md(target / "PILOT_RESEARCHER_CHECKLIST.md", f"""
# Pilot Study Researcher Checklist & Analysis Template (V{VERSION})

{_meta_block(cfg)}

## Pre-Pilot Checklist (Complete Before Activating `PILOT` Mode)
- [ ] Thesis supervisor has reviewed `HUMAN_EVALUATION_PROTOCOL.md`, consent forms, and `QUESTIONNAIRE_REVIEW_MATRIX.xlsx`.
- [ ] Researcher configuration updated in `/evaluation/admin` -> **Study Settings** (confirm full legal name, faculty, department, supervisor, official academic email, academic year).
- [ ] Native Khmer reviewer has reviewed `SmartRobor_Questionnaire_Khmer.docx` and `SmartRobor_Informed_Consent_Khmer.docx`.
- [ ] Local Ollama (`qwen3:4b`) and FastAPI (`port 8172`) health verified; `SMARTROBOR_EVAL_ADMIN_TOKEN` configured in environment.
- [ ] Mode deliberately switched from `TEST` to `PILOT` (`ACTIVATE PILOT`).

## During Each Pilot Session (5–10 Consenting Adults)
- [ ] Confirm participant is 18+ and consents voluntarily without coercion.
- [ ] Observe Screen 01–14 without prompting answers; record confusion points in `PILOT_OBSERVATION_FORM.docx`.
- [ ] Note start time, end time, device type (physical mobile vs laptop), and any technical/Khmer errors.
- [ ] Test at least one participant pausing/resuming and one test withdrawal check (if consented for flow verification).

## Post-Pilot Completion & Analysis Template
| Metric | Pilot Observation (N = ___) | Action Needed Before REAL Study |
|---|---|---|
| Mean completion time (target 10–20 min) | | |
| Confusing questionnaire items (by ID) | | |
| Khmer terminology / numeral issues | | |
| Technical / HTTP / mobile layout issues | | |
| Unclear AI recommendations or financial wording | | |
| Supervisor sign-off for `REAL` mode (`ACTIVATE REAL`) | Pending | |
"""))

    # 14. SESSION_RECOVERY_GUIDE.md (Phase 16)
    md_files.append(_write_md(target / "SESSION_RECOVERY_GUIDE.md", f"""
# Secure Participant Session Recovery Guide (V{VERSION})

## Three Distinct Identifiers (Never Conflated)
1. **Participant ID (`P-XXXXXXXXXX`):** Pseudonymous research identifier shown in exports and admin tables. **Cannot authenticate or unlock a session by itself.**
2. **Private Resume Credential (`RSM-...`):** High-entropy recovery secret stored server-side only as a salted SHA-256 hash. Required together with `Participant ID` (or `Session ID`) to recover an evaluation after closing a browser or switching devices.
3. **Private Withdrawal Code (`WDR-XXXX-XXXX-XXXX`):** High-entropy deletion secret stored server-side only as a salted SHA-256 hash. Required together with `Participant ID` to permanently withdraw and delete responses.

## Security & Browser Handling
- Tab-scoped `sessionStorage` enables seamless reload (`F5`) recovery and is automatically cleared when the tab closes or the participant clicks **Exit / Clear Screen**.
- Zero credentials are written to `localStorage`, URLs, analytics, server logs, or exported research files.
- **Session Expiry:** Unsubmitted sessions automatically expire after `session_ttl_hours` (default `72` hours), returning HTTP `410 Gone`.
- **Optimistic Locking:** Concurrent multi-tab edits check `expected_draft_version` and return HTTP `409 Conflict` to prevent silent overwrites.
- **Immutability After Submission:** Submitted evaluations are read-only and cannot be modified.
"""))

    # 15. RESEARCHER_CONFIGURATION_GUIDE.md (Phase 16)
    md_files.append(_write_md(target / "RESEARCHER_CONFIGURATION_GUIDE.md", f"""
# Researcher Configuration & REAL-Mode Readiness Gate Guide (V{VERSION})

## Configuration Precedence
1. Base defaults in `config/v77.json` (contains draft values `Namchheav`, `ACLEDA University of Business`, `Business Information Technology and Financial Technology`; unconfirmed fields left blank).
2. Persistent researcher updates saved via `/evaluation/admin` → **7. Study Settings** (`PUT /api/v7_7/admin/config`, logged in `evaluation_audit_log`).
3. Process environment variable overrides (documented in `.env.example`, never storing real secrets in git).

## Mandatory Fields Enforced Before `ACTIVATE REAL`
Activating `REAL` evaluation mode (`POST /api/v7_7/admin/mode`) is blocked with HTTP `422` unless **all 13 mandatory metadata fields** (`study_title_km`, `study_title_en`, `researcher_name`, `university_name`, `faculty_name`, `department_name`, `academic_program`, `supervisor_name`, `contact_info`, `academic_year`, `research_purpose_en`, `research_purpose_km`, `data_retention_period`) are non-empty non-placeholders **AND** `ethics_review_status` is set to `APPROVED_BY_SUPERVISOR`, `APPROVED_BY_ETHICS_AND_SUPERVISOR`, or `APPROVED`. `TEST` mode remains always available for development.
"""))

    # -------------------- QUESTIONNAIRE_REVIEW_MATRIX.xlsx --------------------
    matrix_rows = build_questionnaire_review_matrix()
    wb_m = openpyxl.Workbook()
    ws_m = wb_m.active
    ws_m.title = "Questionnaire_Review_Matrix"
    ws_m.freeze_panes = "A2"
    m_cols = [
        "question_id", "question_type", "construct", "original_english", "original_khmer",
        "proposed_english", "proposed_khmer", "measurement_objective", "reason_for_modification",
        "supervisor_review_status", "khmer_reviewer_status",
    ]
    ws_m.append(m_cols)
    hdr_fill = PatternFill(start_color="0F766E", end_color="0F766E", fill_type="solid")
    hdr_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    for cell in ws_m[1]:
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    for mr in matrix_rows:
        ws_m.append([mr[c] for c in m_cols])
    for r_i in range(2, ws_m.max_row + 1):
        for cell in ws_m[r_i]:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    ws_m.auto_filter.ref = f"A1:{get_column_letter(len(m_cols))}{ws_m.max_row}"
    for idx, width in enumerate([12, 18, 26, 42, 42, 42, 42, 32, 38, 24, 24], start=1):
        ws_m.column_dimensions[get_column_letter(idx)].width = width
    matrix_xlsx_path = target / "QUESTIONNAIRE_REVIEW_MATRIX.xlsx"
    wb_m.save(matrix_xlsx_path)

    # -------------------- 6 EDITABLE WORD (.docx) DOCUMENTS --------------------
    docx_files: list[str] = []

    # DOCX 1: SmartRobor_Questionnaire_Khmer.docx
    doc_q_km = _setup_docx("Noto Sans Khmer")
    _add_heading(doc_q_km, f"កម្រងសំណួរវាយតម្លៃប្រព័ន្ធ SmartRobor AI ({QUESTIONNAIRE_VERSION})", level=1)
    doc_q_km.add_paragraph(f"សាកលវិទ្យាល័យ (សេចក្តីព្រាង)៖ {_val_or_pending(meta.get('university_name'))} | កម្មវិធីសិក្សា៖ {_val_or_pending(meta.get('academic_program'))}")
    doc_q_km.add_paragraph(f"អ្នកស្រាវជ្រាវ (សេចក្តីព្រាង)៖ {_val_or_pending(meta.get('researcher_name'))} | សាស្ត្រាចារ្យដឹកនាំ៖ {_val_or_pending(meta.get('supervisor_name'), 'រង់ចាំការបញ្ជាក់')}")
    doc_q_km.add_paragraph("មាត្រដ្ឋានឆ្លើយតប៖ 1 = មិនយល់ស្របខ្លាំង | 2 = មិនយល់ស្រប | 3 = អព្យាក្រឹត | 4 = យល់ស្រប | 5 = យល់ស្របខ្លាំង | NA = មិនពាក់ព័ន្ធ")
    for sec in QUESTIONNAIRE_SECTIONS:
        _add_heading(doc_q_km, sec["title_km"], level=2)
        tbl = doc_q_km.add_table(rows=1, cols=7)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.style = "Table Grid"
        for i, h in enumerate(["កូដ", "សំណួរវាយតម្លៃ", "1", "2", "3", "4", "5/NA"]):
            tbl.rows[0].cells[i].text = h
        for q in sec["questions"]:
            r = tbl.add_row().cells
            r[0].text = q["item_code"]
            r[1].text = q["text_km"]
            for i in range(2, 7):
                r[i].text = "☐"
    _add_heading(doc_q_km, "សំណួរមតិយោបល់បើកទូលាយ (មិនតម្រូវឱ្យបំពេញ)", level=2)
    for fb in OPEN_FEEDBACK_QUESTIONS:
        doc_q_km.add_paragraph(f"{fb['code']}. {fb['prompt_km']}\n________________________________________________________________________")
    p1 = target / "SmartRobor_Questionnaire_Khmer.docx"
    doc_q_km.save(p1)
    docx_files.append(str(p1))

    # DOCX 2: SmartRobor_Questionnaire_English.docx
    doc_q_en = _setup_docx("Calibri")
    _add_heading(doc_q_en, f"SmartRobor AI — Human Evaluation Questionnaire ({QUESTIONNAIRE_VERSION})", level=1)
    doc_q_en.add_paragraph(f"University (Draft): {_val_or_pending(meta.get('university_name'))} | Program: {_val_or_pending(meta.get('academic_program'))}")
    doc_q_en.add_paragraph(f"Researcher (Draft): {_val_or_pending(meta.get('researcher_name'))} | Supervisor: {_val_or_pending(meta.get('supervisor_name'), 'Pending confirmation')} | Status: {INSTRUMENT_STATUS}")
    doc_q_en.add_paragraph("Scale: 1 = Strongly Disagree | 2 = Disagree | 3 = Neutral | 4 = Agree | 5 = Strongly Agree | NA = Not Applicable")
    for sec in QUESTIONNAIRE_SECTIONS:
        _add_heading(doc_q_en, f"Section {sec['section_code']} ({sec['construct_code']}): {sec['title_en']}", level=2)
        tbl = doc_q_en.add_table(rows=1, cols=7)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.style = "Table Grid"
        for i, h in enumerate(["Code", "Statement", "1", "2", "3", "4", "5/NA"]):
            tbl.rows[0].cells[i].text = h
        for q in sec["questions"]:
            r = tbl.add_row().cells
            r[0].text = q["item_code"]
            r[1].text = q["text_en"]
            for i in range(2, 7):
                r[i].text = "☐"
    _add_heading(doc_q_en, "Open-Ended Qualitative Feedback (Optional)", level=2)
    for fb in OPEN_FEEDBACK_QUESTIONS:
        doc_q_en.add_paragraph(f"{fb['code']}. {fb['prompt_en']}\n________________________________________________________________________")
    p2 = target / "SmartRobor_Questionnaire_English.docx"
    doc_q_en.save(p2)
    docx_files.append(str(p2))

    # DOCX 3: SmartRobor_Informed_Consent_Khmer.docx
    doc_c_km = _setup_docx("Noto Sans Khmer")
    _add_heading(doc_c_km, f"ការយល់ព្រមចូលរួមក្នុងការស្រាវជ្រាវ — SmartRobor AI V{VERSION}", level=1)
    doc_c_km.add_paragraph(f"ចំណងជើងការសិក្សា៖ {meta['study_title_km']}")
    doc_c_km.add_paragraph(f"សាកលវិទ្យាល័យ (សេចក្តីព្រាង)៖ {_val_or_pending(meta.get('university_name'))}")
    doc_c_km.add_paragraph(f"អ្នកស្រាវជ្រាវ (សេចក្តីព្រាង)៖ {_val_or_pending(meta.get('researcher_name'))} | សាស្ត្រាចារ្យដឹកនាំ៖ {_val_or_pending(meta.get('supervisor_name'), 'រង់ចាំការបញ្ជាក់')}")
    doc_c_km.add_paragraph(f"អ៊ីមែលទំនាក់ទំនងសិក្សា៖ {_val_or_pending(meta.get('contact_info'), 'រង់ចាំការបញ្ជាក់')} | ស្ថានភាព៖ {meta['ethics_review_status']}")
    _add_heading(doc_c_km, "សេចក្តីបញ្ជាក់ការយល់ព្រម (មិនធីកជាមុន — ត្រូវធីកទាំង ៤ ដើម្បីចូលរួម)", level=2)
    for stmt in [
        "☐ ខ្ញុំបញ្ជាក់ថាខ្ញុំមានអាយុចាប់ពី ១៨ ឆ្នាំឡើងទៅ។",
        "☐ ខ្ញុំបានអាន និងយល់ពីគោលបំណងស្រាវជ្រាវ និងការរក្សាភាពឯកជនបែបអនាមិកក្លែងកាយ (មិនប្រមូលឈ្មោះ លេខទូរស័ព្ទ ឬអ៊ីមែល)។",
        "☐ ខ្ញុំយល់ថាការចូលរួមគឺស្ម័គ្រចិត្ត ហើយខ្ញុំអាចបដិសេធ ឬដកខ្លួននៅពេលណាក៏បានដោយប្រើលេខកូដដកខ្លួនផ្ទាល់ខ្លួន។",
        "☐ ខ្ញុំយល់ថា SmartRobor AI ជាប្រព័ន្ធគំរូស្រាវជ្រាវសិក្សា ប្រើការប៉ាន់ស្មានសាកល្បង និងមិនធានាប្រាក់ចំណេញទេ។",
        "☐ (មិនតម្រូវឱ្យបំពេញ — លំនាំដើមបិទ) ខ្ញុំយល់ព្រមបន្ថែមឱ្យរក្សាទុកអត្ថបទសន្ទនាសាកល្បងសម្រាប់វិភាគកំហុសភាសាខ្មែរ។",
    ]:
        doc_c_km.add_paragraph(stmt)
    doc_c_km.add_paragraph("\nលេខសម្គាល់អ្នកចូលរួម៖ P-____________________    កាលបរិច្ឆេទ៖ ____________________")
    p3 = target / "SmartRobor_Informed_Consent_Khmer.docx"
    doc_c_km.save(p3)
    docx_files.append(str(p3))

    # DOCX 4: SmartRobor_Informed_Consent_English.docx
    doc_c_en = _setup_docx("Calibri")
    _add_heading(doc_c_en, f"Informed Consent Form — SmartRobor AI V{VERSION}", level=1)
    doc_c_en.add_paragraph(f"Study Title: {meta['study_title_en']}")
    doc_c_en.add_paragraph(f"University (Draft): {_val_or_pending(meta.get('university_name'))} | Program: {_val_or_pending(meta.get('academic_program'))}")
    doc_c_en.add_paragraph(f"Researcher (Draft): {_val_or_pending(meta.get('researcher_name'))} | Supervisor: {_val_or_pending(meta.get('supervisor_name'), 'Pending confirmation')}")
    doc_c_en.add_paragraph(f"Academic Contact: {_val_or_pending(meta.get('contact_info'), 'Pending official email')} | Status: {meta['ethics_review_status']}")
    _add_heading(doc_c_en, "Participant Consent Statements (Unchecked by Default)", level=2)
    for stmt in [
        "☐ I confirm that I am 18 years of age or older.",
        "☐ I understand the study purpose and pseudonymous confidentiality rules (no name, phone, email, or national ID collected).",
        "☐ I understand participation is voluntary and I may decline or withdraw an incomplete or completed evaluation at any time using my private withdrawal code.",
        "☐ I understand SmartRobor AI is an academic prototype using simulated estimates, with profitability ML disabled, and does not guarantee profit.",
        "☐ (Optional — Default OFF) I separately consent to recording my test chat messages for Khmer NLP error analysis.",
    ]:
        doc_c_en.add_paragraph(stmt)
    doc_c_en.add_paragraph("\nPseudonymous Participant ID: P-____________________    Date: ____________________")
    p4 = target / "SmartRobor_Informed_Consent_English.docx"
    doc_c_en.save(p4)
    docx_files.append(str(p4))

    # DOCX 5: SmartRobor_Research_Methodology.docx
    doc_meth = _setup_docx("Calibri")
    _add_heading(doc_meth, f"SmartRobor AI V{VERSION} — Human Evaluation Research Methodology", level=1)
    doc_meth.add_paragraph(f"University (Draft): {_val_or_pending(meta.get('university_name'))} | Researcher (Draft): {_val_or_pending(meta.get('researcher_name'))}")
    doc_meth.add_paragraph(f"Study Code: {cfg['study_code']} | Questionnaire: {QUESTIONNAIRE_VERSION} | Status: {meta['ethics_review_status']} | REAL N = 0 (NOT STARTED)")
    _add_heading(doc_meth, "1. Mixed-Methods Controlled Study Design", level=2)
    doc_meth.add_paragraph(
        "This methodology evaluates SmartRobor AI V7.7.1 with Cambodian stakeholders across a 14-screen bilingual workflow, "
        "combining standardized scenario testing, 8-construct adapted TAM/IS-Success Likert evaluation (31 single-focused items + 6 optional open-ended items), "
        "single-blind expert relevance judging (0–3 scale with non-AI catalog controls), and 9-criterion Khmer linguistic review."
    )
    _add_heading(doc_meth, "2. Preliminary Recruitment Plan & Pilot Separation", level=2)
    tbl_rec = doc_meth.add_table(rows=1, cols=2)
    tbl_rec.style = "Table Grid"
    tbl_rec.rows[0].cells[0].text = "Participant Category"
    tbl_rec.rows[0].cells[1].text = "Preliminary Target"
    for grp, cnt in plan["targets"].items():
        r = tbl_rec.add_row().cells
        r[0].text = grp
        r[1].text = str(cnt)
    r_tot = tbl_rec.add_row().cells
    r_tot[0].text = "Total Preliminary Target (Separate Pilot: 5–10)"
    r_tot[1].text = str(plan["total_target"])

    _add_heading(doc_meth, "3. Privacy, Session Recovery & Statistical Integrity", level=2)
    doc_meth.add_paragraph(
        "Participation is pseudonymous with salted SHA-256 withdrawal and recovery credentials, optional transcript consent (OFF by default), "
        "strict TEST/PILOT/REAL database isolation, small-cell demographic suppression (k < 5), and a programmatic REAL-mode readiness gate. "
        "Statistical reporting distinguishes task completion from algorithmic correctness and participant perception from deterministic Decimal calculation accuracy, "
        "reporting explicit states (NOT_STARTED, INSUFFICIENT_DATA, NOT_APPLICABLE, NOT_EVALUATED, AVAILABLE)."
    )
    p5 = target / "SmartRobor_Research_Methodology.docx"
    doc_meth.save(p5)
    docx_files.append(str(p5))

    # DOCX 6: PILOT_OBSERVATION_FORM.docx (Phase 15 & 16)
    doc_obs = _setup_docx("Calibri")
    _add_heading(doc_obs, f"SmartRobor AI V{VERSION} — Pilot Study Researcher Observation Form", level=1)
    doc_obs.add_paragraph(f"University (Draft): {_val_or_pending(meta.get('university_name'))} | Mode: PILOT (5–10 Consenting Adults, Separate from REAL)")
    doc_obs.add_paragraph("Pilot Session #: ______   Date: ____________   Device (Physical Mobile / Laptop): ________________   Language (KM / EN): ______")
    doc_obs.add_paragraph("Start Time: ________   End Time: ________   Total Duration (min): ________   Participant Category: ________________________")
    _add_heading(doc_obs, "1. Workflow Observation Checklist", level=2)
    obs_tbl = doc_obs.add_table(rows=1, cols=4)
    obs_tbl.style = "Table Grid"
    for i, h in enumerate(["Stage", "Smooth?", "Hesitation / Error Observed", "Suggested Fix"]):
        obs_tbl.rows[0].cells[i].text = h
    for stage in [
        "Screen 01–03: Welcome, Research Info & Informed Consent",
        "Screen 04: Private Receipt (Copy / Download / Understand Withdrawal)",
        "Screen 05–06: Profile & Instructions",
        "Screen 07: AI Testing Workspace & Scenario Tasks",
        "Screen 08–10: Recommendations, Financial & Khmer Ratings",
        "Screen 11–12: 31-Item Questionnaire & Open Feedback",
        "Screen 13–14: Review, Submission & Shared-Device Exit",
        "Session Refresh / Resume Check (if tested)",
    ]:
        r = obs_tbl.add_row().cells
        r[0].text = stage
        r[1].text = "☐ Yes  ☐ No"
        r[2].text = ""
        r[3].text = ""
    _add_heading(doc_obs, "2. Post-Session Verbal Debrief Questions", level=2)
    for q_deb in [
        "1. Were any Khmer words or questionnaire statements unclear or unnatural?",
        "2. Did any business recommendation or financial estimate seem unrealistic for Cambodia?",
        "3. Did you experience any mobile scrolling, keyboard, or button-tapping issues?",
        "4. Was the session duration comfortable (target 10–20 minutes)?",
    ]:
        doc_obs.add_paragraph(f"{q_deb}\n________________________________________________________________________")
    p6 = target / "PILOT_OBSERVATION_FORM.docx"
    doc_obs.save(p6)
    docx_files.append(str(p6))

    return {
        "markdown_files": md_files,
        "docx_files": docx_files,
        "xlsx_files": [str(matrix_xlsx_path)],
    }
