"""V7 Supplier & Procurement Planning Engine.

Searches existing MoC and OSM directories strictly separately.
Never invents phone numbers, emails, prices, delivery terms, or confirmed supplier agreements.
Supports user-entered supplier quotations and deterministic procurement cost calculation.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal as D

from src.v6.advisor import suppliers as v6_suppliers
from src.v6.engine import Profile

PROCUREMENT_TEMPLATES: dict[str, dict[str, list[str]]] = {
    "cafe": {
        "equipment": ["Espresso machine", "Coffee grinder", "Commercial refrigerator", "POS terminal"],
        "inventory": ["Roasted coffee beans", "Fresh milk & condensed milk", "Syrups & tea leaves"],
        "packaging": ["Paper/plastic cups", "Lids, straws & carrier bags"],
        "maintenance": ["Espresso machine descaling & technician"],
        "transportation": ["Local ingredient delivery"],
        "keywords": ["coffee", "packaging", "milk"],
    },
    "restaurant": {
        "equipment": ["Commercial gas stoves", "Refrigerators & freezers", "Kitchen prep tables", "Cookware"],
        "inventory": ["Fresh produce & meats", "Rice, noodles & dry seasonings", "Beverages"],
        "packaging": ["Takeaway food containers", "Napkins & cutlery"],
        "maintenance": ["Kitchen exhaust & refrigeration service"],
        "transportation": ["Daily morning market / wholesale delivery"],
        "keywords": ["food", "vegetable", "beverage"],
    },
    "clothes": {
        "equipment": ["Display racks & hangers", "Garment steamer", "Mirrors & lighting", "POS"],
        "inventory": ["Seasonal apparel stock", "Sizing assortment"],
        "packaging": ["Branded shopping bags", "Price tags & labels"],
        "maintenance": ["Air conditioning & lighting maintenance"],
        "transportation": ["Wholesale courier / logistics"],
        "keywords": ["fabric", "textile", "garment"],
    },
    "office_it": {
        "equipment": ["Diagnostic toolkit", "Soldering station", "Test workbench", "Backup drives"],
        "inventory": ["SSDs, RAM modules, cables & replacement screens", "Thermal paste & cleaning kits"],
        "packaging": ["Anti-static bags", "Service job sheets"],
        "maintenance": ["Software diagnostic licenses"],
        "transportation": ["On-site pickup/delivery courier"],
        "keywords": ["computer", "electronics", "it"],
    },
}

DEFAULT_PROCUREMENT = {
    "equipment": ["Core operational tools & hardware", "POS / record-keeping device"],
    "inventory": ["Initial working stock / raw materials (verify local quotes)"],
    "packaging": ["Customer packaging & labeling supplies"],
    "maintenance": ["Periodic equipment servicing"],
    "transportation": ["Inbound supplier delivery & local logistics"],
    "keywords": ["wholesale", "supply"],
}


def build_supplier_plan(project_data: dict) -> dict:
    category = project_data.get("business_category", "custom")
    province = project_data.get("province", "Phnom Penh")
    district = project_data.get("district")
    needs = PROCUREMENT_TEMPLATES.get(category, DEFAULT_PROCUREMENT)

    p = Profile(province=province, district=district)
    candidates = v6_suppliers(p, category)
    if not candidates.get("MoC") and not candidates.get("OSM"):
        # Fallback search by first procurement keyword
        candidates = v6_suppliers(p, category, keyword=needs["keywords"][0])

    # Format candidates cleanly without inventing contact info or prices
    formatted = {"MoC": [], "OSM": []}
    for src in ("MoC", "OSM"):
        for row in candidates.get(src, [])[:10]:
            formatted[src].append(
                {
                    "id": row.get("id"),
                    "company_name": row.get("name_en") or row.get("name_km") or row.get("id"),
                    "company_name_km": row.get("name_km"),
                    "business_activity": row.get("activities") or row.get("tags") or "Unspecified",
                    "registration_status": row.get("registration_status") if src == "MoC" else "N/A (OSM)",
                    "province": row.get("province"),
                    "district": row.get("district"),
                    "location_precision": row.get("location_precision"),
                    "source": src,
                    "matched_keywords": row.get("matched", []),
                    "verification_status": "UNVERIFIED_CANDIDATE",
                    "verification_note": "Potential directory match only. Contact details, pricing, stock, and delivery terms are NOT available in source records and must be verified directly.",
                }
            )

    # Calculate deterministic procurement cost from user-entered supplier quotations
    quotes = project_data.get("supplier_quotes") or []
    worksheet = []
    total_procurement = D(0)
    for q in quotes:
        up = D(str(q["unit_price"]))
        qty = int(q["quantity"])
        line_total = (up * D(qty)).quantize(D("0.01"), rounding=ROUND_HALF_UP)
        total_procurement += line_total
        worksheet.append(
            {
                "item_name": q["item_name"],
                "supplier_name": q["supplier_name"],
                "category": q.get("category", "equipment"),
                "unit_price": float(up),
                "quantity": qty,
                "line_total": float(line_total),
                "notes": q.get("notes", ""),
                "verified_by_user": bool(q.get("verified_by_user")),
                "evidence_status": "USER_PROVIDED",
            }
        )

    return {
        "province": province,
        "business_category": category,
        "procurement_requirements": {
            "equipment": needs["equipment"],
            "inventory": needs["inventory"],
            "packaging": needs["packaging"],
            "maintenance": needs["maintenance"],
            "transportation": needs["transportation"],
        },
        "directory_candidates": formatted,
        "quotation_worksheet": worksheet,
        "total_quoted_procurement_cost": float(total_procurement.quantize(D("0.01"))),
        "currency": project_data.get("currency", "USD"),
        "disclaimer": (
            "SmartRobor AI does not invent supplier phone numbers, prices, or delivery contracts. "
            "Directory matches from MoC and OSM are listed separately and require independent verification."
        ),
    }
