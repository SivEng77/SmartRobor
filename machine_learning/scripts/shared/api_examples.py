location = dict(province="Phnom Penh", latitude=11.5564, longitude=104.9282)
profile = location | dict(
    investment_budget=5000,
    emergency_reserve=1000,
    max_monthly_rent=300,
    available_space=40,
    preferred_categories=["cafe"],
    expected_monthly_income=400,
)
financial = dict(
    currency="USD",
    investment_budget=5000,
    emergency_reserve=1000,
    equipment_cost=1500,
    initial_inventory=300,
    setup_cost=300,
    monthly_rent=250,
    monthly_salary=150,
    monthly_utilities=60,
    other_monthly_cost=100,
    contribution_margin=0.55,
    monthly_revenue=2000,
    monthly_cogs=600,
    unit_price=3,
    tax_and_interest=40,
    expected_monthly_income=400,
)
requests = {
    "recommend": profile,
    "financial-analysis": financial,
    "risk-assessment": financial,
    "competition-analysis": location | dict(category="cafe"),
    "location-analysis": location,
    "compare-businesses": profile | dict(categories_to_compare=["cafe", "hotel"]),
    "business-cluster": location,
    "profitability-prediction": {},
}
