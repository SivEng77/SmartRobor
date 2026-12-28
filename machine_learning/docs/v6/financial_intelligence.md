# Financial Intelligence

Use one currency per scenario. Available capital equals max(0, budget less reserve). A reserve above budget blocks affordability and returns a shortfall. Disposable household income subtracts living expenses, separate commitments and debt. Supply distinct expenses to avoid duplication.

USD screening uses the existing simulated templates and three months of fixed costs. Owned sites remove monthly rent. KHR screening requires exchange_rate with positive khr_per_usd, source and observed_on in ISO date format. The caller supplies and verifies the quote. The service rounds converted capital down and protected reserves up to cents. No default exchange rate exists. KHR-only scenarios need no conversion.

The LLM has no write access to these computations. Scenario inputs are user assumptions. Financial outputs are Decimal calculations with display rounding. Census totals and directory records are historical context. Neither establishes future earnings. Missing personal expenses suppress coverage. ROI needs explicit tax and interest costs.
