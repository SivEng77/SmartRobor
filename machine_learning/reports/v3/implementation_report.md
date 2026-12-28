# SmartRobor AI v3 | Cambodia research release

23 December 2026 · Exploratory suitability screening · [Data audit](dataset_quality.md) · [Inventory](dataset_utilization.csv) · [Feature definitions](feature_inventory.csv)

## Using this build

From D:\AI-Research with the existing environment active, run `python -m uvicorn api.main:app --reload`. Open [Dashboard](http://127.0.0.1:8000/ui) or [Swagger](http://127.0.0.1:8000/docs). No rebuild is needed for the prepared index. Legacy APIs, v2 model diagnostics and original survey models remain available. The v3 HTML pages use the same origin and token middleware.

| Route | Function |
|---|---|
| GET /api/v3/datasets | Usage, scope, table sizes, nulls, ranking weights and rules |
| POST /api/v3/location-intelligence | Existing location fields plus category, indexed counts, nearest record, concentric radii and province context |
| POST /api/v3/recommend | Existing v2 Profile input, complete eligibility screening, explanations and reranked top N |
| POST /api/v3/compare-businesses | Comparison profile with categories_to_compare and the same v3 ranking |

## What changes the score

The original engine computed local context but populated budget and preference alone. V3 keeps physical USD eligibility, user exclusions, rent caps, space limits, emergency reserve and cost calculations. All eligible categories are reranked before truncation. Missing local POIs previously blocked v2. V3 still validates the province and permits financial-only screening with a warning when geographic evidence is insufficient.

The [configuration](../../config/v3.yaml) contains every category-to-feature hypothesis. A café might benefit from universities, colleges, offices and hotels. Hotel proximity to attractions or transport might support visitor access. These assumptions need field verification. More mapped facilities can reflect better mapping. Same-category concentration can also signal a productive cluster. The default screening preference is lower concentration among observed competitors.

| Factor | Points available | Rule |
|---|---:|---|
| Budget | 35 | Percentage of spendable funds remaining after simulated launch and working capital |
| Preference | 7 | 100 for a match and 0 otherwise when preferences supplied |
| Competition | 12 | 100 / (1 + 10 × recorded category share), positive rival counts only |
| Proximity | 16 | 100 × d / (d + 3) for positive complementary density d per km² |
| Transport | 5 | 100 × n / (n + 3) for positive recorded transport count n |
| Measured demand and profitability | 12 and 13 | Reserved, disabled |

Geographic weights require 20 or more non-road records. Counts use haversine distance to representative points across the whole circle, including nearby provinces. Census and office context refer to the selected province. Nearest recorded rival can be outside the radius. The midpoint road indicator is descriptive. The coverage percentage is the sum of active points, at most 75. Active weights are normalized to sum to one. Missing factors can change relative weights across candidates. Scores are sensitive to these choices and have no probability interpretation. Ties favor lower costs then category name. Experience and tolerance inform risk flags. Income, profitability and demand remain unknown. Registration trends, unreviewed sectors and province-wide establishment totals receive no ranking weight.

## Results

[Six-way results](recommendation_comparison.csv) · [Site checks](geographic_validation.csv) · [Panel experiment](model_comparison.csv)

Two census-validated locations per province used a 1 km radius, USD 500 reserve, USD 1,500 rent cap and 200 m². Each site tested USD 5,000, 10,000 and 30,000 without preferences and USD 10,000 with a café preference. Offset sites are sensitivity probes, without any claim of available rental premises.

| Variant | First-choice changes against v2 in 180 comparable cases |
|---|---:|
| v2 | 0 |
| Budget alone | 45 |
| Budget and preference | 0 |
| Geographic, adding competition and transport | 20 |
| Market context, adding complementary proximity | 59 |
| Integrated v3 | 55 |

Of 200 scenarios, v2 lacked an eligible response in 20 due to local POI coverage. V3 returned choices in all 200. Within-province first choices differed in 40 of 100 paired profiles. Among the 25 reference sites, 21 met the feature threshold and four had limited coverage. Of 25 offset sites seven met the threshold, 16 were limited and two had no non-road records. With USD 5,000 and no preference the reference winners were fast food in 12 provinces, clothing in 10 and café in three. At USD 10,000 a café preference raised café wins from two to 23. Every reference and offset repeated identically for the USD 5,000 test.

![Local evidence and sensitivity](sensitivity.png)

![Census distribution](premises.png)

The separate live Mondul Kiri check used 12.4558, 107.1881, 5 km, USD 5,000 investment, USD 1,000 reserve, USD 300 rent cap and 40 m². Both responses returned HTTP 200. V2 ranked fast food first at 19.25. V3 ranked café first at 20.80, followed by fast food at 20.02 and clothing at 19.98. V3 found 137 non-road features, 10 café records, 13 offices, 14 hotels and eight transport features. The legacy picker displayed 139 POIs under its separate tag and geometry rules. Small margins warrant local checks.

There are no independent ranking judgments. Changes measure sensitivity only. The unweighted formal panel logistic experiment used log baseline headcount and finance obstacle severity for subsequent headcount growth. It trained on 94 firms from 2013–16 and evaluated 101 different firms from 2016–23. ROC AUC was 0.618 versus 0.500 for a prior baseline. Balanced accuracy was 0.500 for both. This target differs from the existing informal survey models. No pre-launch profitability model is enabled.

## Rebuild and verification

The full research environment uses requirements.txt. Keep the audited archive in Downloads. Run from the project root with the activated virtual environment. These offline modules rebuild the v3 artifacts only.

```powershell
python -m scripts.v3_sources
python -m scripts.v3_osm
python -m scripts.v3_inventory
python -m scripts.v3_panel
python -m scripts.v3_context
python -m scripts.v3_compare
python -m scripts.v3_research
python -m pytest -q
```

Restart the API after rebuilding cached data. With Chrome, Python Playwright and an unauthenticated local instance, run `python tests/browser/verify_dashboard.py` and `python tests/browser/verify_location_search.py`. The release run passed 182 backend tests, all 25 browser references, both intelligence pages, 19 playground entries, Khmer responsive checks, stale-response handling and emulated GPS. Notebooks 25–36 executed with saved outputs.

Before using this for investment decisions, collect independent site relevance assessments, audited operating locations, footfall, local rents and deposits, category margins, actual monthly accounts and longitudinal outcomes linked to pre-launch features. Validate weights and geographic hypotheses on new sites. Check coverage and calibration by province. No observed rank change establishes better investment returns.
