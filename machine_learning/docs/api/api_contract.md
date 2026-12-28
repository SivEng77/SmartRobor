# Screening contract v2

Base URL is http://127.0.0.1:8000/api/v2. Use application/json. Send Authorization Bearer with the private service token when configured. Every response receives X-Request-ID. See openapi.json, example_response.json and SmartRobor.postman_collection.json. The collection targets localhost. Add inherited bearer authentication for a protected environment.

| Method | Relative route | Payload or output |
|---|---|---|
| GET | /health | Loaded province, profile and grid counts |
| GET | /model-info | Prediction availability and version |
| GET | /categories | Catalog codes and bilingual names |
| GET | /provinces | Valid census names |
| GET | /locations/provinces | Bilingual references, provenance, boundary availability and coverage within 1 km |
| GET | /locations/provinces/{province_code} | One reference by numeric census code |
| POST | /locations/resolve | Resolve latitude, longitude and radius_m to a province, selected coverage and up to 150 nearby markers |
| POST | /recommend | Profile to simulation ranking |
| POST | /financial-analysis | Finance to conservative, base and optimistic scenarios |
| POST | /competition-analysis | Location and category to counts, nearest distance and density |
| POST | /location-analysis | Location to province census and POI mix |
| POST | /business-cluster | Location to exploratory 1 km cell or unavailable |
| POST | /risk-assessment | Finance to flags and evidence gaps |
| POST | /compare-businesses | Profile plus categories_to_compare with 2–12 distinct codes |
| POST | /profitability-prediction | Empty object to unavailable status |

```json
{"province":"Phnom Penh","latitude":11.5564,"longitude":104.9282,"investment_budget":5000,"emergency_reserve":1000,"currency":"USD","max_monthly_rent":300,"available_space":40,"preferred_categories":["cafe"],"working_capital_months":3,"language":"km"}
```

Coordinates are WGS84 decimal degrees, space is m², radius is meters, rent and goals are monthly. Use one monetary unit per payload, preferably decimal strings. Null indicates unavailable. Analysis responses include engine_version and dataset_version. HTTP 200 may have status unavailable or a successful empty list. HTTP 401 indicates failed authorization, 422 indicates validation errors and 500 is a generic internal failure. Preserve the request identifier when escalating. Province is checked against 2022 geometry. District and commune are descriptive only.

The location resolver rejects points without a unique province match with HTTP 422. The reference and selected coverage counts describe recorded POIs. NO_RECORDS means zero, LIMITED means 1–19 and UNVERIFIED means 20 or more. Completeness is unknown in every case. Check markers_truncated before using the marker list.

Legacy /, /health, /categories, /provinces and /recommend retain their unprefixed contracts. The latter expects max_rent and USD. Its ranking uses the original relative competition assumption for compatibility. Use v2 for evidence-limited screening.