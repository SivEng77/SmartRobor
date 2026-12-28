"""Descriptive screening flags. Thresholds are research assumptions."""


def assess(
    f: dict,
    rent: float,
    market: dict | None = None,
    experience: float | None = None,
    tolerance: str = "MEDIUM",
    language: str = "en",
) -> dict:
    flags = []

    def flag(code, en, km):
        flags.append(dict(code=code, reason=km if language == "km" else en))

    fixed = f["monthly_fixed_cost"]
    if f["funding_gap"] > 0:
        flag("GAP", "Funding falls short.", "ទុនមិនគ្រប់គ្រាន់។")
    if (f["monthly_cash_flow"] or 0) < 0:
        flag("LOSS", "Monthly cash flow is negative.", "លំហូរសាច់ប្រាក់ប្រចាំខែអវិជ្ជមាន។")
    if (
        fixed
        and f["available_budget"] - f["startup_cost"]
        < fixed * {"LOW": 6, "MEDIUM": 3, "HIGH": 1}[tolerance]
    ):
        flag(
            "RESERVE",
            "Cash buffer below selected threshold.",
            "សាច់ប្រាក់បម្រុងក្រោមកម្រិតកំណត់។",
        )
    if fixed > f["available_budget"] / 4:
        flag(
            "FIXED",
            "Fixed costs exceed 25% of usable capital.",
            "ចំណាយថេរលើស ២៥% នៃទុនអាចប្រើបាន។",
        )
    if fixed and rent > fixed / 2:
        flag("RENT", "Rent exceeds half of fixed costs.", "ថ្លៃជួលលើសពាក់កណ្តាលនៃចំណាយថេរ។")
    if (f["payback_months"] or 0) > 36:
        flag("PAYBACK", "Payback exceeds three years.", "ការសងទុនលើសបីឆ្នាំ។")
    if market and market["nearby_pois"] >= 20 and market["local_share"] >= 0.1:
        flag(
            "CONCENTRATION",
            "Category represents at least 10% of nearby records.",
            "ប្រភេទនេះមានយ៉ាងតិច ១០% នៃកំណត់ត្រាក្បែរ។",
        )
    if experience is not None and experience < 1:
        flag("NEW", "Less than one year of experience.", "បទពិសោធន៍តិចជាងមួយឆ្នាំ។")
    if f["income_compatible"] is False:
        flag("INCOME", "Net income misses the goal.", "ប្រាក់ចំណូលសុទ្ធក្រោមគោលដៅ។")
    level = (
        "HIGH"
        if any(i["code"] in ("GAP", "LOSS") for i in flags)
        else "MEDIUM"
        if flags
        else "INSUFFICIENT_DATA"
        if f["net_profit"] is None
        else "LOW"
    )
    return dict(
        level=level,
        factors=flags,
        uncertainty=[
            "DEMAND_UNKNOWN",
            "FINANCES_UNVERIFIED",
            "LIMITED_POI"
            if not market or market["nearby_pois"] < 20
            else "POI_COMPLETENESS_UNKNOWN",
        ],
    )
