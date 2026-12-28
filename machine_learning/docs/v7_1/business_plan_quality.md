# SmartRobor AI V7.1 — Business Plan Content & Explainable Quality Score

## 1. Domain Personalization Across 10 Cambodian SME Archetypes

In V7.1 (`src/v7/planning/generator.py`), `resolve_domain_profile()` tailors customer problems, daily operational workflows, quality-control checklists, risk profiles, and interview validation questions across 10 concrete archetypes:
1. Coffee Shop (`cafe`)
2. Restaurant (`restaurant`)
3. Online & Boutique Clothing Store (`clothes`)
4. Computer & Laptop Repair (`computer_repair`)
5. IT Support Service (`office_it`)
6. Mobile Phone Repair (`phone_repair`)
7. Neighborhood Laundry (`laundry`)
8. Agribusiness & Farm Produce (`agriculture` / `012`)
9. Digital Marketing Studio (`digital_marketing`)
10. Lean Home-Based Venture (`home_based`)

Every generated plan also attaches an explicit 4-part epistemic summary:
1. **What is known** (Census 2022, MoC partial snapshot, OSM features, user-stated budget/reserve)
2. **What is assumed** (user/simulated costs, unvalidated customer demand)
3. **What requires verification** (customer willingness to pay, 3 written supplier quotes, GDT/MoC obligations)
4. **What the entrepreneur should do next** (20–30 interviews, quote collection, low-cost trial launch)

## 2. Explainable 10-Criterion Business Plan Quality Score (`src/v7_1/quality_score.py`)

Configurable weights in `config/v71.json` (summing to 100):
- `information_completeness` (14%)
- `financial_consistency` (14%)
- `evidence_coverage` (10%)
- `missing_assumptions_clarity` (10%)
- `market_research_completeness` (10%)
- `operational_preparation` (10%)
- `customer_validation_preparation` (8%)
- `risk_identification` (8%)
- `reference_completeness` (8%)
- `document_consistency` (8%)

Scores are computed dynamically from real project artifacts (never hardcoded), return a missing-information checklist and practical suggestions, and carry an explicit disclaimer stating that document quality is **NOT** a business success probability.
