# V4 verification · 23 December 2026

| Check | Observed result |
|---|---|
| Python 3.12.10 and pip check | No broken requirements |
| First baseline | 181 passed and one Windows temporary-directory permission error |
| Baseline using a fresh workspace temp directory | 182 passed |
| Final pytest run | 226 passed including 44 new cases, one existing pandas Excel engine warning, 9.84 s |
| SQLite quick check and foreign keys | OK and no broken references |
| Excel reconciliation | 30,874 IDs and 120,009 activities agree by multiplicity after normalizing an empty cell |
| Registration ID 1000000083 | One MoC result with null distance and no business pin |
| Chrome at 1440 × 890 and 390 × 890 | All nine V4 pages loaded, recommendation drill-down filtered the directory, no page errors or HTTP failures |
| Browser map test | 25 administrative polygons alone for no-GPS lookup, additional markers for nearby search |
| Review browser test | Administrator approved, marked uncertain and rejected on an isolated copy. Live database contains zero decisions |
| Prior browser suites | All 25 location references, Khmer mobile flows, dashboard, API playground and history checks passed with V3 explicitly selected for legacy ranking |
| Notebooks | 37–48 executed and reopened with saved output and no error cells. Windows Jupyter emitted local kernel transport and event loop warnings |
| Packaging | Docker and PostgreSQL were not run |

The 23 V4 paths appear in docs/openapi_v4.json. Tests exercise list and partial search, details, activities, branches, similar businesses, distance, admin filters, reference data, aggregates, supplier shortlist, evaluation, three intelligence endpoints, recommendations, comparison and review authorization. The review fixture uses synthetic same-name records in a separate SQLite database. No synthetic entries are imported into the directory.

Local in-process TestClient timings are in performance_results.csv. No claims about concurrent traffic or production latency. See docs/v4_testing_guide.md for reruns.