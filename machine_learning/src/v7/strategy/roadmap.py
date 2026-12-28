"""V7 Interactive 30 / 60 / 90-Day Business Action Roadmap.

Does NOT invent current Cambodian legal, tax, or licensing rules; provides an explicit
official-source verification checklist wherever regulatory confirmation is required.
"""

from __future__ import annotations

import uuid


def _task(phase: str, title: str, description: str, priority: str, owner: str = "Founder", cost: float = 0.0, deps: list[str] | None = None) -> dict:
    return {
        "id": "task_" + uuid.uuid4().hex[:8],
        "phase": phase,
        "title": title,
        "description": description,
        "priority": priority,
        "responsible_person": owner,
        "estimated_cost": cost,
        "due_date": None,
        "dependencies": deps or [],
        "completed": False,
        "notes": "",
    }


def generate_roadmap(project_data: dict, financial: dict | None = None) -> dict:
    prov = project_data.get("province", "Cambodia")
    btype = project_data.get("business_type", "PHYSICAL")
    fa = project_data.get("financial_assumptions") or {}

    t1 = _task("PHASE_A_30D", "Validate business idea & interview potential customers", f"Conduct 20–30 structured interviews with target buyers in {prov} to test pricing and problem fit.", "HIGH")
    t2 = _task("PHASE_A_30D", "Conduct physical & online competitor survey", "Map direct and indirect local competitors on foot and online; compare prices, hours, and service quality.", "HIGH")
    t3 = _task("PHASE_A_30D", "Obtain written supplier quotations", "Collect written quotes from at least 3 independent suppliers for equipment, inventory, and packaging.", "HIGH")
    t4 = _task("PHASE_A_30D", "Verify location & lease terms" if btype != "ONLINE" else "Verify home workspace & logistics setup", "Confirm foot traffic, rental deposit, utility rates, and lease renewal caps before signing." if btype != "ONLINE" else "Confirm storage space, packaging workflow, and courier pickup coverage.", "HIGH")
    t5 = _task("PHASE_A_30D", "Finalize deterministic financial assumptions", "Replace any simulated or placeholder estimates with verified vendor quotes and re-check break-even sales.", "HIGH", deps=[t3["id"]])
    t6 = _task("PHASE_A_30D", "Review applicable registration, tax & licensing requirements", "Verify current requirements directly with official Cambodian authorities (Ministry of Commerce Single Portal, General Department of Taxation, and local commune/municipality office). SmartRobor does not provide legal advice.", "HIGH")

    t7 = _task("PHASE_B_60D", "Prepare premises & utility connections" if btype != "ONLINE" else "Set up online storefront & KHQR payment", "Complete layout, lighting, signage, and safety setup within renovation budget." if btype != "ONLINE" else "Configure Facebook/TikTok/Telegram ordering workflow and business KHQR account.", "HIGH", cost=float(fa.get("renovation") or 0), deps=[t4["id"]])
    t8 = _task("PHASE_B_60D", "Acquire core equipment & initial inventory", "Purchase verified equipment and initial opening stock per supplier comparison worksheet.", "HIGH", cost=float(fa.get("equipment") or 0) + float(fa.get("initial_inventory") or 0), deps=[t3["id"], t5["id"]])
    t9 = _task("PHASE_B_60D", "Establish primary & backup supplier agreements", "Confirm reorder lead times, minimum order quantities, and backup vendor contacts.", "MEDIUM", deps=[t3["id"]])
    t10 = _task("PHASE_B_60D", "Finalize product/service menu, SOPs & quality checklist", "Test recipes/workflows, unit costs, and staff training checklist.", "MEDIUM", deps=[t8["id"]])
    t11 = _task("PHASE_B_60D", "Create branding, packaging & launch marketing channels", "Prepare logo, signage/packaging, Facebook/TikTok/Telegram profiles, and opening promo assets.", "MEDIUM", cost=float(fa.get("marketing_launch") or 0))

    t12 = _task("PHASE_C_90D", "Conduct soft / trial launch", "Open initially to a controlled customer cohort to test fulfillment speed and service consistency.", "HIGH", deps=[t7["id"], t8["id"], t10["id"]])
    t13 = _task("PHASE_C_90D", "Collect structured customer feedback", "Record customer satisfaction, repeat visits, and reasons for any lost sales during weeks 1–4.", "HIGH", deps=[t12["id"]])
    t14 = _task("PHASE_C_90D", "Track daily sales, COGS & actual operating costs", "Log daily cash inflow/outflow and compare against V7 base and conservative monthly targets.", "HIGH", deps=[t12["id"]])
    t15 = _task("PHASE_C_90D", "Adjust pricing, menu & marketing mix from actual data", "Refine unit margins, cut underperforming SKUs/ads, and evaluate whether break-even trajectory is realistic.", "MEDIUM", deps=[t13["id"], t14["id"]])

    tasks = [t1, t2, t3, t4, t5, t6, t7, t8, t9, t10, t11, t12, t13, t14, t15]
    return summarize_roadmap(tasks)


def summarize_roadmap(tasks: list[dict]) -> dict:
    total = len(tasks)
    done = sum(1 for t in tasks if t.get("completed"))
    pct = round(100.0 * done / total, 1) if total else 0.0
    by_phase = {}
    for ph in ("PHASE_A_30D", "PHASE_B_60D", "PHASE_C_90D"):
        ph_tasks = [t for t in tasks if t.get("phase") == ph]
        ph_done = sum(1 for t in ph_tasks if t.get("completed"))
        by_phase[ph] = {
            "total": len(ph_tasks),
            "completed": ph_done,
            "progress_pct": round(100.0 * ph_done / len(ph_tasks), 1) if ph_tasks else 0.0,
        }
    return {
        "total_tasks": total,
        "completed_tasks": done,
        "progress_pct": pct,
        "by_phase": by_phase,
        "tasks": tasks,
        "six_month_objectives": [
            "Achieve consistent monthly break-even volume verified from actual sales ledger",
            "Maintain at least 3 months of operating fixed costs in business cash reserve",
            "Validate repeat customer retention rate before expanding overhead",
        ],
        "twelve_month_objectives": [
            "Review full 12-month actual P&L and cash flow against initial assumptions",
            "Decide on reinvestment, staffing, or second-channel expansion based on verified cash surplus",
        ],
        "legal_verification_checklist": [
            "Confirm whether business structure requires MoC Business Registration (registrationservices.gov.kh)",
            "Verify current General Department of Taxation (GDT) taxpayer regime (Small / Medium / Large)",
            "Check sector-specific municipal/ministry permits (e.g., food hygiene, pharmacy, clinic, tourism) directly with local authorities",
        ],
    }
