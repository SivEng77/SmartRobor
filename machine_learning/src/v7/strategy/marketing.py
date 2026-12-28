"""V7 Practical Cambodia Marketing Strategy Generator (Budget-Synced to Financial Plan)."""

from __future__ import annotations


def generate_marketing_strategy(project_data: dict, financial: dict | None = None, lang: str = "en") -> dict:
    km = lang == "km"
    bname = project_data.get("business_name", "Business")
    prov = project_data.get("province", "Cambodia")
    btype = project_data.get("business_type", "PHYSICAL")
    usp = project_data.get("unique_selling_proposition") or (
        "គុណភាពស្ថិតស្ថេរ តម្លៃសមរម្យ និងសេវាកម្មឆាប់រហ័ស (សម្មតិកម្ម)"
        if km
        else "Consistent quality, transparent pricing, and responsive local service (hypothesis to validate)"
    )
    customers = project_data.get("target_customers") or (
        [f"អតិថិជនក្នុងតំបន់ {prov} (ត្រូវសម្ភាសន៍ផ្ទៀងផ្ទាត់)"]
        if km
        else [f"Local residents and commuters in {prov} (hypothesis — validate via interviews)"]
    )

    fa = project_data.get("financial_assumptions") or {}
    monthly_mkt = float(fa.get("marketing") or 0)
    launch_mkt = float(fa.get("marketing_launch") or 0)
    currency = project_data.get("currency", "USD")

    channels = [
        {"channel": "Facebook Page & Local Groups", "role": "Primary local awareness, catalog showcase & Messenger orders", "budget_share_pct": 40},
        {"channel": "TikTok Short Video", "role": "Behind-the-scenes product demos & local discovery reels", "budget_share_pct": 25},
        {"channel": "Telegram Channel / Direct Support", "role": "Repeat customer updates, pre-orders & fast customer service", "budget_share_pct": 10},
        {"channel": "Physical Signage & Local Promo" if btype != "ONLINE" else "Online Marketplace / Creator Collabs", "role": "Walk-in visibility, grand-opening flyers & QR menu/catalog" if btype != "ONLINE" else "Digital cross-promotion and social proof", "budget_share_pct": 15},
        {"channel": "Referral & Loyalty Program", "role": "Repeat-visit punch card or friend-referral discount", "budget_share_pct": 10},
    ]

    calendar_30d = [
        {"week": "Week 1 (Days 1–7)", "focus": "Brand setup & soft validation", "activities": ["Set up Facebook Page, TikTok profile, and Telegram order channel", "Publish Khmer/English price list & location pin (if physical)", "Collect feedback from 15–20 trial customers"]},
        {"week": "Week 2 (Days 8–14)", "focus": "Local awareness & content testing", "activities": ["Post 3 short demo videos showing product/service quality", "Launch small geo-targeted local test promotion within monthly budget", "Measure cost per inquiry — do not scale before verifying conversion"]},
        {"week": "Week 3 (Days 15–21)", "focus": "Trial launch & referrals", "activities": ["Run soft-opening trial offer for repeat/referred buyers", "Partner with 1–2 complementary non-competing local shops or student groups", "Collect structured customer reviews & objection notes"]},
        {"week": "Week 4 (Days 22–30)", "focus": "Review & optimize", "activities": ["Compare actual daily customer volume against break-even target", "Pause low-performing channels and adjust messaging/pricing assumptions", "Plan Month 2 retention campaign for first-time buyers"]},
    ]

    return {
        "brand_positioning": f"{bname} positions in {prov} around: {usp}",
        "target_audience_hypotheses": customers,
        "marketing_mix_4p": {
            "product": project_data.get("products_services_summary") or [p["name"] for p in (fa.get("products") or [])] or ["Core product/service offering (define in Step 6)"],
            "price": "Aligned directly with user-entered selling prices and positive contribution margin assumptions.",
            "place": f"{btype} operations in {prov}" + (f" ({project_data.get('district')})" if project_data.get("district") else ""),
            "promotion": "Phased digital (Facebook/TikTok/Telegram) + referral/loyalty incentives bounded by budget.",
        },
        "channels": channels,
        "content_ideas": [
            "Khmer & English short video introducing the founder and quality standards",
            "Clear transparent price menu & KHQR payment convenience",
            "Customer problem-to-solution showcase",
            "Behind-the-scenes sourcing & preparation transparency",
        ],
        "customer_acquisition_plan": "Start with organic local community reach and small testable ad spend; track daily inquiries vs break-even sales.",
        "customer_retention_plan": "Follow up via Telegram/Messenger, offer simple repeat-buyer loyalty rewards, and act quickly on customer feedback.",
        "budget_alignment": {
            "currency": currency,
            "launch_marketing_budget": launch_mkt,
            "monthly_marketing_budget": monthly_mkt,
            "annual_ongoing_marketing_budget": round(monthly_mkt * 12, 2),
            "synced_with_financial_plan": True,
        },
        "calendar_30_days": calendar_30d,
        "disclaimer": "Marketing tactics are practical hypotheses. SmartRobor AI does not promise guaranteed customer counts, conversion rates, or sales growth.",
    }
