# SmartRobor AI testing dashboard

From D:\AI-Research with the existing Python virtual environment active, run the same application as before.

```powershell
python -m uvicorn api.main:app --reload
```

Open [Dashboard](http://127.0.0.1:8000/ui) or [Swagger](http://127.0.0.1:8000/docs). One FastAPI process serves the browser assets and API on the same origin. No frontend build or launcher is required. Refresh the browser after editing CSS or JavaScript. Stop the server with Ctrl+C in its terminal.

AI Recommendation and Business Comparison use v3. Dataset Intelligence lists the audited tables. Location Intelligence uses the v3 PBF index. The picker and legacy pages retain their POI sample. Their totals can differ. See the [v3 research report](../../reports/v3/implementation_report.md) for the scoring rules and limitations.

## Access and privacy

The dashboard HTML and a fixed list of bundled assets are public GET resources so the token prompt can load. The existing bearer middleware protects all data requests, Swagger and the OpenAPI document when SMARTROBOR_TOKEN is set. Enter the service token through API access. It stays in page memory until refresh. The dashboard cannot transfer authorization to an independent Swagger tab. Use the existing authorized client for protected documentation.

Selecting a province updates the coordinates and preserves the radius. Click the map, drag the pin, edit Advanced Settings or choose Use My Location to resolve a precise point against census boundaries. GPS permission is requested only on click. Reset Location restores the current province reference. The five geographic analysis pages share the selection within the tab. Local maps use simplified census geometry. Map colors show establishment counts from 2022. Zoom and point to a province to inspect it. There are no external tiles or third-party location calls. The API checks full province boundaries. District and commune stay disabled until reliable administrative data is available. The local Leaflet map displays up to 150 nearby records. The count includes all records in the radius. Sparse coverage does not establish that there are few competitors. Location records are attributed to OpenStreetMap contributors and may be incomplete.

Requests and responses remain in the current tab by default. Test History retains up to 40 manual tests, excluding automatic startup reads. Opting into browser storage also saves existing history, including financial amounts and precise coordinates. Uncheck the option to remove that stored copy. Clear history removes the list. Explicitly downloaded JSON files remain on disk. Keep secrets out of the JSON editor. Use a trusted local browser profile and avoid shared computers for sensitive testing.

## Suggested test sequence

1. Check the connection, version, health-request time, mode and coverage on Dashboard. Select a profile and choose Find My Business. The colored budget ring previews input amounts only.
2. Review the form and request JSON. The five USD profiles at the default Phnom Penh point use these values.

| Profile | Investment | Reserve | Rent cap | Space in m² |
|---|---:|---:|---:|---:|
| Small | 2,000 | 500 | 150 | 20 |
| Medium | 5,000 | 1,000 | 300 | 40 |
| Large | 10,000 | 1,500 | 500 | 80 |
| High investment | 30,000 | 5,000 | 1,000 | 200 |
| Enterprise | 100,000 | 10,000 | 3,000 | 500 |

3. Run Analyze My Business. Inspect exclusions on the small profile. On a qualifying profile check the evidence coverage, effective weights, risks, explanations and financial details. Save Result downloads that option as JSON. Compare Business prefills the comparison form. Select two to five categories. Unavailable metrics stay blank or marked unavailable for excluded options.
4. Financial Analysis and Risk Assessment start with example inputs from scripts/shared/api_examples.py. Use one currency throughout. Sales and contribution margin determine variable costs on the server. Cost of goods must fit within those costs. Clear both cost of goods and sales to test missing revenue. Net income needs tax and interest. The charts display returned numbers. A missing forecast cannot be plotted.
5. Market Analysis shows the census and nearby category counts. Choose a category to open Competitor Analysis. Business Clustering shows the returned cell profile and ID when available. The service does not return individual competitor coordinates or grid identifiers.
6. Model Information separates aggregate research metrics for experiment D from the live prediction gate. Test the prediction endpoint with an empty object. A successful HTTP response can report unavailable.
7. API Testing accepts only the listed v2 and v3 routes. Choose an example, edit the JSON and execute. Review HTTP status, request ID, duration and returned JSON. Replay from Test History issues a fresh API request. Requests time out after 15 seconds.

## Implementation and checks

- api/dashboard.py serves /ui and the allowlisted /ui-static resources. /ui-data/map returns simplified province rings and aggregate establishment counts. /ui-data/research reads only selected model names and mean ROC-AUC from reports/v2/comparison.csv. Neither route changes the existing OpenAPI schema.
- web/js/api.js contains the fixed route list, example inputs and Fetch client. app.js manages the forms and results. charts.js uses local Chart.js and SVG. locale.js holds shared labels and icons. Inter, Noto Sans Khmer and Chart.js 4.4.9 are bundled with license files in web/assets.
- Run `python -m pytest -q` for the backend suite. `tests/browser/verify_dashboard.py` and `tests/browser/verify_location_search.py` are optional live integration tests for an existing unauthenticated local instance using Playwright for Python and Chrome. Neither starts a server. See [province results](location_test_results.md). Browser testing dependencies are unnecessary for dashboard use.
- The interface supports English and Khmer. Technical field names, raw backend reasons and some diagnostics remain in their original language. The API ranks physical USD simulations only. Standalone calculations also support KHR. Suitability is a weighted index. Profitability prediction remains disabled.
