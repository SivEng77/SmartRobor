"""V7 Interactive Business Model Canvas (9 Standard Osterwalder Blocks)."""

from __future__ import annotations

import uuid

from src.v7.validation.schemas import CANVAS_BLOCKS


def _item(text: str, source: str = "ai_suggestion", confirm: bool = True) -> dict:
    return {
        "id": "bmc_" + uuid.uuid4().hex[:8],
        "text": text,
        "source": source,
        "needs_confirmation": confirm,
    }


def generate_canvas(project_data: dict, financial: dict | None = None, lang: str = "en") -> dict:
    """Build structured 9-block Business Model Canvas grounded in user profile & assumptions."""
    km = lang == "km"
    bname = project_data.get("business_name", "Business")
    prov = project_data.get("province", "Cambodia")
    btype = project_data.get("business_type", "PHYSICAL")
    usp = project_data.get("unique_selling_proposition") or ""
    customers = project_data.get("target_customers") or []
    channels = project_data.get("sales_channels") or project_data.get("marketing_channels") or []
    products = (project_data.get("financial_assumptions") or {}).get("products") or []
    equip = project_data.get("existing_equipment") or []
    skills = project_data.get("skills") or []

    blocks = {
        "key_partners": [
            _item(
                f"អ្នកផ្គត់ផ្គង់វត្ថុធាតុដើម និងឧបករណ៍ក្នុងខេត្ត{prov} (ត្រូវផ្ទៀងផ្ទាត់តម្លៃផ្ទាល់)"
                if km
                else f"Local ingredient/inventory & equipment suppliers in {prov} (verify quotes directly)",
                "ai_suggestion",
                True,
            ),
            _item(
                "សេវាដឹកជញ្ជូន និងធនាគារ/KHQR សម្រាប់ការទូទាត់"
                if km
                else "Local delivery couriers and KHQR / mobile banking payment rails",
                "ai_suggestion",
                True,
            ),
        ],
        "key_activities": [
            _item(
                "ការផលិត/រៀបចំផលិតផល ការគ្រប់គ្រងស្តុក និងការត្រួតពិនិត្យគុណភាពប្រចាំថ្ងៃ"
                if km
                else "Daily product/service delivery, inventory control, and quality consistency",
                "ai_suggestion",
                True,
            ),
            _item(
                "ការផ្សព្វផ្សាយឌីជីថល និងការថែទាំអតិថិជន"
                if km
                else "Customer acquisition, social media engagement, and daily cash-flow tracking",
                "ai_suggestion",
                True,
            ),
        ],
        "key_resources": [
            *(
                [_item(f"Existing equipment: {', '.join(equip)}", "user", False)]
                if equip
                else [_item("Core operating equipment & startup working capital", "ai_suggestion", True)]
            ),
            *(
                [_item(f"Founder skills: {', '.join(skills)}", "user", False)]
                if skills
                else [_item("Owner operational skills & staff training", "ai_suggestion", True)]
            ),
            _item(
                f"Business location/channel: {btype} ({project_data.get('available_premises') or 'premises to confirm'}) in {prov}",
                "user",
                project_data.get("available_premises") is None,
            ),
        ],
        "value_propositions": [
            *(
                [_item(usp, "user", False)]
                if usp
                else [
                    _item(
                        f"ដំណោះស្រាយគុណភាព និងតម្លៃសមរម្យពី {bname} (សម្មតិកម្ម — ត្រូវសាកសួរអតិថិជន)"
                        if km
                        else f"Reliable, locally tailored value from {bname} (hypothesis — validate with customer interviews)",
                        "ai_suggestion",
                        True,
                    )
                ]
            ),
        ],
        "customer_relationships": [
            _item(
                "សេវាកម្មរួសរាយរាក់ទាក់ Telegram/Facebook Messenger និងកម្មវិធីអតិថិជនស្មោះត្រង់"
                if km
                else "Direct personal service, Telegram/Facebook support, and repeat-buyer loyalty offers",
                "ai_suggestion",
                True,
            )
        ],
        "channels": [
            *([_item(ch, "user", False) for ch in channels] if channels else [
                _item(
                    "ហាងផ្ទាល់ Facebook, TikTok និង Telegram"
                    if km
                    else ("Facebook, TikTok, Telegram & direct online delivery" if btype == "ONLINE" else "Physical storefront + Facebook, TikTok & Telegram"),
                    "ai_suggestion",
                    True,
                )
            ])
        ],
        "customer_segments": [
            *([_item(c, "user", False) for c in customers] if customers else [
                _item(
                    f"អតិថិជនគោលដៅក្នុងតំបន់ {prov} (សម្មតិកម្ម — ត្រូវផ្ទៀងផ្ទាត់តម្រូវការពិត)"
                    if km
                    else f"Local buyers in {prov} (hypothesis — validate actual willingness to pay)",
                    "ai_suggestion",
                    True,
                )
            ])
        ],
        "cost_structure": [
            _item(
                f"Startup investment: {financial['currency']} {financial['capital_summary']['total_startup_investment']:,.2f}; Monthly fixed: {financial['currency']} {financial['monthly_expense_breakdown']['total_monthly_fixed']:,.2f}",
                "observed_evidence",
                False,
            )
            if financial and financial.get("status") == "COMPUTED"
            else _item("Startup capex, inventory, rent/utilities, salaries & marketing (enter assumptions in Financial Plan)", "ai_suggestion", True)
        ],
        "revenue_streams": [
            *(
                [
                    _item(
                        f"{p['name']} @ {project_data.get('currency', 'USD')} {p['selling_price']} (est. {p['expected_daily_sales']}/day)",
                        "user",
                        True,
                    )
                    for p in products[:5]
                ]
                if products
                else [_item("Direct product/service sales (define pricing & volume assumptions in Step 6)", "ai_suggestion", True)]
            )
        ],
    }
    return {
        "language": lang,
        "blocks": blocks,
        "block_order": list(CANVAS_BLOCKS),
        "confirmation_note": (
            "Items marked needs_confirmation=true are planning hypotheses and must be verified with customers and suppliers."
        ),
    }


def regenerate_canvas_block(existing_canvas: dict, block_key: str, project_data: dict, financial: dict | None = None, lang: str = "en") -> dict:
    if block_key not in CANVAS_BLOCKS:
        raise ValueError(f"Unknown Business Model Canvas block: {block_key}")
    fresh = generate_canvas(project_data, financial=financial, lang=lang)
    updated = dict(existing_canvas or fresh)
    blocks = dict(updated.get("blocks", {}))
    blocks[block_key] = fresh["blocks"][block_key]
    updated["blocks"] = blocks
    return updated
