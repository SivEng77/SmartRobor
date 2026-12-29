"""V7 Business Plan Quality Evaluator & Blank Bilingual Human Evaluation Workbook Builder."""

from __future__ import annotations

import json
import re
from pathlib import Path

import openpyxl

from src.directory import ROOT
from src.v7.validation.schemas import SECTION_KEYS

UNSUPPORTED_CLAIM_PATTERNS = (
    r"guaranteed\s+profit",
    r"100%\s+success",
    r"guaranteed\s+customers",
    r"ធានាថា.*ចំណេញ",
)


def evaluate_business_plan(project: dict) -> dict:
    """Compute objective automated quality metrics on a generated V7 business plan."""
    plan = project.get("plan") or {}
    sections = plan.get("sections") or {}
    fin = project.get("financial") or {}
    market = project.get("market") or {}

    present_keys = [k for k in SECTION_KEYS if k in sections and sections[k].get("narrative")]
    completeness_pct = round(100.0 * len(present_keys) / len(SECTION_KEYS), 2)

    # Cash flow reconciliation check across all 3 scenarios
    fin_computed = fin.get("status") == "COMPUTED"
    reconciled_all = False
    if fin_computed:
        reconciled_all = all(
            fin["scenarios"][sc]["cash_flow_reconciled"]
            for sc in ("conservative", "base", "optimistic")
        )

    # Financial numeric consistency between capital_summary and financial_plan section
    numeric_consistent = True
    if fin_computed and "financial_plan" in sections:
        sec_fin = sections["financial_plan"].get("structured", {})
        numeric_consistent = (
            sec_fin.get("capital_summary") == fin.get("capital_summary")
        )

    # Citation & unsupported claim audit
    refs = sections.get("references_assumptions", {}).get("structured", {})
    citations_count = len(refs.get("data_sources", [])) + len(refs.get("rag_evidence_citations", []))
    unsupported_hits = 0
    for sec in sections.values():
        txt = str(sec.get("narrative") or "")
        for pat in UNSUPPORTED_CLAIM_PATTERNS:
            if re.search(pat, txt, re.I):
                unsupported_hits += 1

    # Evidence coverage (fraction of key data sources active)
    ev_flags = [
        bool(market.get("economic_census_2022", {}).get("total_establishments")),
        market.get("moc_registered_layer", {}).get("province_total_registered_records", 0) >= 0,
        market.get("osm_mapped_layer", {}).get("province_total_mapped_features", 0) >= 0,
        fin_computed,
        bool(project.get("swot")),
        bool(project.get("canvas")),
    ]
    evidence_coverage_pct = round(100.0 * sum(ev_flags) / len(ev_flags), 2)

    missing_handled = isinstance(plan.get("missing_information"), list) and (
        bool(plan["missing_information"]) == (project["completeness"]["completeness_pct"] < 100)
    )

    return {
        "project_id": project["id"],
        "business_name": project["business_name"],
        "category": project["business_category"],
        "province": project["data"].get("province"),
        "language": plan.get("language", "en"),
        "section_completeness_pct": completeness_pct,
        "sections_present": len(present_keys),
        "sections_expected": len(SECTION_KEYS),
        "financial_computed": fin_computed,
        "financial_numeric_consistent": numeric_consistent,
        "cash_flow_reconciled": reconciled_all if fin_computed else None,
        "evidence_coverage_pct": evidence_coverage_pct,
        "citations_count": citations_count,
        "unsupported_claim_count": unsupported_hits,
        "missing_info_handled": missing_handled,
        "generation_time_ms": plan.get("generation_time_ms"),
        "llm_sections": (plan.get("generation_attribution") or {}).get("llm_sections", 0),
        "deterministic_sections": (plan.get("generation_attribution") or {}).get("deterministic_sections", 0),
    }


def export_blank_human_evaluation_workbook(output_dir: Path) -> dict[str, str]:
    """Generate blank bilingual human evaluation workbooks (XLSX + HTML) — ZERO fabricated ratings."""
    output_dir.mkdir(parents=True, exist_ok=True)
    criteria = [
        ("business_usefulness", "Business Usefulness", "ប្រយោជន៍សម្រាប់អាជីវកម្ម"),
        ("practicality", "Practicality in Cambodia", "ភាពអាចអនុវត្តបានជាក់ស្តែងនៅកម្ពុជា"),
        ("financial_clarity", "Financial Clarity & Transparency", "ភាពច្បាស់លាស់នៃការគណនាហិរញ្ញវត្ថុ"),
        ("market_relevance", "Market & Evidence Relevance", "ភាពពាក់ព័ន្ធនៃភស្តុតាងទីផ្សារ"),
        ("khmer_readability", "Khmer Readability & Terminology", "ភាពងាយអាន និងពាក្យបច្ចេកទេសជាភាសាខ្មែរ"),
        ("professional_presentation", "Professional Presentation & Export", "រូបរាងវិជ្ជាជីវៈ និងឯកសារនាំចេញ"),
        ("completeness", "Plan Completeness (17 Sections)", "ភាពពេញលេញនៃផែនការ (១៧ ផ្នែក)"),
        ("overall_satisfaction", "Overall Satisfaction (1–5)", "ការពេញចិត្តសរុប (១–៥)"),
    ]

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Human Evaluation Form"
    ws.append([
        "Reviewer ID (Anonymous)",
        "Reviewer Role (Entrepreneur/Student/Faculty/Fintech)",
        "Evaluated Project ID",
        "Document Language (en/km)",
        *[f"{en} (1-5)" for _, en, _ in criteria],
        "Strengths Observed",
        "Weaknesses / Errors Found",
        "Independent Validation Disclaimer Acknowledged (YES/NO)",
    ])
    # Leave rating rows BLANK (zero fabricated human ratings!)
    for i in range(1, 21):
        ws.append([f"REV-{i:02d}", "", "", "", *["" for _ in criteria], "", "", ""])

    ws2 = wb.create_sheet("Bilingual Rubric")
    ws2.append(["Criterion Key", "English Label", "Khmer Label (ភាសាខ្មែរ)", "Scale", "Guidance"])
    for key, en, km in criteria:
        ws2.append([
            key,
            en,
            km,
            "1 = Poor, 2 = Weak, 3 = Acceptable, 4 = Good, 5 = Excellent",
            "Rate independently. Generated business plans are screening drafts, NOT investment advice.",
        ])
    xlsx_path = output_dir / "v7_human_evaluation_workbook.xlsx"
    wb.save(xlsx_path)

    html_path = output_dir / "v7_human_evaluation_form.html"
    rows_html = "".join(
        f"<tr><td><strong>{en}</strong><br><small>{km}</small></td>"
        f"<td><input type='number' min='1' max='5' placeholder='1-5' aria-label='{en}'></td>"
        f"<td><input type='text' placeholder='Comments / មតិយោបល់'></td></tr>"
        for _, en, km in criteria
    )
    html_path.write_text(
        f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>SmartRobor AI V7 — Independent Human Evaluation Form</title>
<style>body{{font-family:Inter,'Khmer UI',sans-serif;max-width:920px;margin:24px auto;padding:0 16px;color:#0f172a}}table{{width:100%;border-collapse:collapse;margin:16px 0}}th,td{{border:1px solid #cbd5e1;padding:10px;text-align:left}}th{{background:#f0fdfa;color:#0f766e}}input{{padding:6px 8px;width:95%}}.note{{background:#fef3c7;padding:12px;border-radius:8px;margin:12px 0}}</style></head>
<body><h1>SmartRobor AI V7 — Independent Human Evaluation Form / ទម្រង់វាយតម្លៃដោយអ្នកជំនាញ</h1>
<div class="note"><strong>Notice / សេចក្ដីជូនដំណឹង:</strong> All ratings start blank. Generated business plans are research screening tools, NOT independently validated investment advice.</div>
<table><thead><tr><th>Criterion / លក្ខណៈវិនិច្ឆ័យ</th><th>Rating (1–5)</th><th>Notes / កំណត់ចំណាំ</th></tr></thead><tbody>{rows_html}</tbody></table></body></html>""",
        encoding="utf8",
    )
    return {"xlsx": str(xlsx_path), "html": str(html_path)}
