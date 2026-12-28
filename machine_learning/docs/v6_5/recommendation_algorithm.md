# Screening and seasonal planning

Normalize aliases, enforce exclusions and protect the reserve before scoring. config/v65.json assigns 20 points to budget, 15 each to skills, sustainability and preferences, 10 each to location, competition and market, and 5 to time. Diverse mode prioritizes the first result in each category. Each result exposes simulated provenance. A missing cost blocks screening for that business.

For each month multiply customers by days, scenario factor and seasonal volume factor. Multiply transactions by price minus unit cost, subtract fixed costs and supplied tax and interest, then add the net to prior cash. Opening cash subtracts startup from available budget. The largest negative balance gives the shortage. Flat monthly summaries and the seasonal series answer different questions.

scripts.v6_5_financial_analysis.evaluate_ranking separates 350 development and 150 held-out synthetic profiles across 25 jurisdictions. On the full lists, preferred top-five matches were 42/150 for V4 and V5.1, 44 for V6 and 45 for V6.5. The shared candidate comparison tied at 42. V6.5 reached 22% top-one, 29.3% top-three and 30% top-five, with 45/46 eligible matches, 78% coverage and zero observed budget or reserve violations. The one-case gain over V6 is weak evidence. Preference agreement measures software behavior. It cannot establish business success.

[Release report and replication evidence](../../reports/v6_5/implementation_report.md)
