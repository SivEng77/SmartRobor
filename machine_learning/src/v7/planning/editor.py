"""V7 Interactive AI-Assisted Business Plan Editor.

Supports natural-language commands (budget change, location change, rent vs own comparison,
conservative scenario, shorten, Khmer translation, explain risks/failure, regenerate SWOT/marketing)
plus direct manual section editing while NEVER silently overwriting unrelated user edits.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from decimal import Decimal as D

from src.v5.intent import extract as v5_extract
from src.v6_6.finance import normalize_numerals
from src.v7.financial.engine import compute_financial_plan
from src.v7.market.intelligence import analyze_market_and_competitors
from src.v7.planning.generator import (
    SECTION_KEYS,
    generate_full_business_plan,
    regenerate_single_section,
)
from src.v7.projects.repository import repo
from src.v7.validation.schemas import EditWithAIRequestV7, ProjectPatchV7

FINANCIAL_DEPENDENT_SECTIONS = ("executive_summary", "financial_plan", "risk_management", "conclusion")


def apply_ai_edit(owner_id: str, project_id: str, req: EditWithAIRequestV7) -> dict:
    project = repo.get(owner_id, project_id)
    # Ensure baseline plan exists before editing
    if not project.get("plan"):
        bundle = generate_full_business_plan(project, language=req.language, use_llm=False)
        project = repo.save_artifacts(
            owner_id,
            project_id,
            **bundle,
            status="GENERATED",
            summary="Auto-generated baseline plan before editor command",
            actor="system",
        )

    # Direct manual section edit (marked edited_manually=True so future regenerations preserve it!)
    if req.manual_content is not None and req.section_key:
        if req.section_key not in SECTION_KEYS:
            raise ValueError(f"Unknown section key: {req.section_key}")
        plan = dict(project["plan"])
        sections = dict(plan["sections"])
        sec = dict(sections[req.section_key])
        if "narrative" in req.manual_content:
            sec["narrative"] = str(req.manual_content["narrative"])
        if "structured" in req.manual_content and isinstance(req.manual_content["structured"], dict):
            sec["structured"] = req.manual_content["structured"]
        sec["edited_manually"] = True
        sec["edit_origin"] = "manual"
        sec["updated_at"] = datetime.now(timezone.utc).isoformat()
        sections[req.section_key] = sec
        plan["sections"] = sections
        updated = repo.save_artifacts(
            owner_id,
            project_id,
            plan=plan,
            status="IN_REVIEW",
            summary=f"Manual edit to section '{req.section_key}'",
            actor="user",
        )
        return {
            "action": "manual_edit",
            "section_key": req.section_key,
            "updated_sections": [req.section_key],
            "preserved_manual_sections": [k for k, v in sections.items() if v.get("edited_manually")],
            "project": updated,
        }

    instr_norm = normalize_numerals(req.instruction)
    low = instr_norm.casefold()
    updated_sections: list[str] = []
    notes: list[str] = []

    # 1. Change investment budget -> validate, cascade deterministic recalculation, refresh dependent sections
    if m := re.search(r"(?:budget|capital|ដើមទុន)\D{0,20}\$?\s*([0-9][0-9,]*(?:\.[0-9]+)?)", low):
        new_budget = D(m.group(1).replace(",", ""))
        project = repo.update(
            owner_id,
            project_id,
            ProjectPatchV7(investment_budget=new_budget),
            actor="ai_editor_cascade",
        )
        new_fin = compute_financial_plan(project["data"])
        plan = dict(project["plan"])
        sections = dict(plan["sections"])
        project_with_fin = dict(project, financial=new_fin)
        for dep_key in FINANCIAL_DEPENDENT_SECTIONS:
            # Always update financial_plan math; preserve unrelated manual narrative edits unless financial_plan
            if dep_key != "financial_plan" and sections.get(dep_key, {}).get("edited_manually"):
                sections[dep_key] = dict(sections[dep_key], financial_outdated_notice=True)
                notes.append(f"Preserved manual edit in '{dep_key}' and flagged for review.")
                continue
            regen = regenerate_single_section(project_with_fin, dep_key, language=req.language or plan.get("language"), use_llm=req.use_llm)
            sections[dep_key] = regen["regenerated_section"]
            updated_sections.append(dep_key)
        plan["sections"] = sections
        updated = repo.save_artifacts(
            owner_id,
            project_id,
            plan=plan,
            financial=new_fin,
            summary=f"Changed investment budget to {new_budget} & recalculated dependent sections",
            actor="ai_editor",
        )
        return {
            "action": "budget_recalculation_cascade",
            "new_budget": float(new_budget),
            "updated_sections": updated_sections,
            "notes": notes,
            "project": updated,
        }

    # 2. Change business location / province
    if re.search(r"change.*location|change.*province|move\s+to|ប្តូរទីតាំង|ប្តូរខេត្ត", low):
        ctx = v5_extract(instr_norm)
        new_prov = ctx.get("province")
        if new_prov and new_prov != project["data"].get("province"):
            project = repo.update(
                owner_id,
                project_id,
                ProjectPatchV7(province=new_prov),
                actor="ai_editor_cascade",
            )
            new_market = analyze_market_and_competitors(project["data"])
            plan = dict(project["plan"])
            sections = dict(plan["sections"])
            proj_m = dict(project, market=new_market)
            for dep_key in ("cover_page", "market_analysis", "competitor_analysis", "swot_analysis"):
                if sections.get(dep_key, {}).get("edited_manually"):
                    notes.append(f"Preserved manual edit in '{dep_key}'.")
                    continue
                regen = regenerate_single_section(proj_m, dep_key, language=req.language or plan.get("language"), use_llm=req.use_llm)
                sections[dep_key] = regen["regenerated_section"]
                updated_sections.append(dep_key)
            plan["sections"] = sections
            updated = repo.save_artifacts(
                owner_id,
                project_id,
                plan=plan,
                market=new_market,
                summary=f"Changed location to {new_prov} & updated market/competitor sections",
                actor="ai_editor",
            )
            return {
                "action": "location_change_cascade",
                "new_province": new_prov,
                "updated_sections": updated_sections,
                "notes": notes,
                "project": updated,
            }

    # 3. Compare renting vs owning a shop (deterministic side-by-side comparison, preserves plan!)
    if re.search(r"compare.*rent.*own|rent.*vs.*own|ជួល.*ផ្ទាល់ខ្លួន", low):
        d_rent = dict(project["data"], available_premises="rent")
        d_own = dict(project["data"], available_premises="own")
        fin_rent = compute_financial_plan(d_rent)
        fin_own = compute_financial_plan(d_own)
        return {
            "action": "compare_rent_vs_own",
            "comparison": {
                "rent_premises": fin_rent.get("capital_summary"),
                "own_premises": fin_own.get("capital_summary"),
                "monthly_fixed_rent": fin_rent.get("monthly_expense_breakdown", {}).get("total_monthly_fixed"),
                "monthly_fixed_own": fin_own.get("monthly_expense_breakdown", {}).get("total_monthly_fixed"),
            },
            "updated_sections": [],
            "project": project,
        }

    # 4. Show more conservative financial scenario
    if re.search(r"conservative|ប្រុងប្រយ័ត្ន|lower\s+sales", low):
        fin = project.get("financial") or compute_financial_plan(project["data"])
        return {
            "action": "conservative_scenario_highlight",
            "conservative_scenario": fin.get("scenarios", {}).get("conservative"),
            "stress_minus_20pct": fin.get("stress_tests", {}).get("revenue_minus_20pct"),
            "updated_sections": [],
            "project": project,
        }

    # 5. Regenerate ONLY SWOT analysis (strictly preserves all other manual edits!)
    if re.search(r"regenerate.*swot|only.*swot|បង្កើត.*swot", low) or req.section_key == "swot_analysis":
        regen = regenerate_single_section(
            project,
            "swot_analysis",
            language=req.language or project["plan"].get("language"),
            use_llm=req.use_llm,
            instructions=req.instruction,
        )
        updated = repo.save_artifacts(
            owner_id,
            project_id,
            plan=regen["plan"],
            swot=regen.get("swot"),
            summary="Regenerated SWOT analysis only (unrelated sections preserved)",
            actor="ai_editor",
        )
        return {
            "action": "regenerate_single_section",
            "updated_sections": ["swot_analysis"],
            "project": updated,
        }

    # 6. Marketing strategy regeneration
    if re.search(r"marketing\s+strategy|យុទ្ធសាស្ត្រទីផ្សារ", low):
        regen = regenerate_single_section(
            project,
            "marketing_strategy",
            language=req.language or project["plan"].get("language"),
            use_llm=req.use_llm,
            instructions=req.instruction,
        )
        updated = repo.save_artifacts(
            owner_id,
            project_id,
            plan=regen["plan"],
            marketing=regen.get("marketing"),
            summary="Regenerated marketing strategy section",
            actor="ai_editor",
        )
        return {
            "action": "regenerate_single_section",
            "updated_sections": ["marketing_strategy"],
            "project": updated,
        }

    # 7. Explain financial risks or why this business may fail
    if re.search(r"risk|fail|បរាជ័យ|ហានិភ័យ", low):
        target_key = req.section_key or "risk_management"
        regen = regenerate_single_section(
            project,
            target_key,
            language=req.language or project["plan"].get("language"),
            use_llm=req.use_llm,
            instructions=req.instruction,
        )
        updated = repo.save_artifacts(
            owner_id,
            project_id,
            plan=regen["plan"],
            summary=f"Refreshed '{target_key}' with risk/failure explanation",
            actor="ai_editor",
        )
        return {
            "action": "explain_risks_or_failure",
            "updated_sections": [target_key],
            "project": updated,
        }

    # 8. Translate section to Khmer / Shorten section / General targeted edit
    target_key = req.section_key or "executive_summary"
    if target_key not in SECTION_KEYS:
        target_key = "executive_summary"
    target_lang = "km" if re.search(r"khmer|ខ្មែរ", low) else (req.language or project["plan"].get("language", "en"))
    regen = regenerate_single_section(
        project,
        target_key,
        language=target_lang,
        use_llm=req.use_llm,
        instructions=req.instruction,
    )
    if re.search(r"shorter|concise|brief|ខ្លី", low):
        sec = regen["regenerated_section"]
        sentences = re.split(r"(?<=[.!?។])\s+", sec["narrative"])
        sec["narrative"] = " ".join(sentences[:2]).strip() or sec["narrative"]
        regen["plan"]["sections"][target_key] = sec
    updated = repo.save_artifacts(
        owner_id,
        project_id,
        plan=regen["plan"],
        summary=f"AI-edited section '{target_key}' ({req.instruction[:60]})",
        actor="ai_editor",
    )
    return {
        "action": "section_ai_edit",
        "updated_sections": [target_key],
        "project": updated,
    }
