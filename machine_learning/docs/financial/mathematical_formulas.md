# Mathematical conventions

For active components A, score = Σ(wᵢsᵢ) / Σwᵢ over A. Coverage is Σwᵢ when all configured weights total 100. Geographic distance is 2R asin(√a), where a = sin²(Δlatitude/2) + cos(latitude₁)cos(latitude₂)sin²(Δlongitude/2) in radians. Density is recorded count / (πr²) with r in kilometers.

Logistic probability = 1 / (1 + exp(−η)) with η = intercept + Σβᵢxᵢ. Brier is mean squared probability error. Log loss averages negative log probability assigned to the observed class. Balanced accuracy averages sensitivity and specificity. F1 is the harmonic mean of precision and recall. Macro F1 averages class F1 values. PR-AUC uses trapezoids while average precision uses recall increments. City summary means assign each city equal weight.

For binary judgments, DCG@K sums relevance divided by log₂(rank + 1). Divide by ideal DCG for NDCG, undefined when no relevant items exist. See financial_formulas.md for the cash model.