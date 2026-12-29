# V4 API contract

Run the existing FastAPI application. The interactive contract is /docs and the generated snapshot is openapi_v4.json. All paths below are relative to /api/v4. Include Authorization Bearer when SMARTROBOR_TOKEN is set. Administrative calls also require X-Review-Token.

| Method | Path | Meaning |
|---|---|---|
| GET | /businesses and /businesses/search | items, total, page, page_size, suggestions and matched name fields |
| GET | /businesses/nearby | latitude and longitude required, radius_m from 1 to 50000 |
| GET | /businesses/statistics | Record counts and overlapping distributions |
| GET | /businesses/{business_id} | Source identity, missing fields, activities and locations |
| GET | /businesses/{business_id}/activities, /locations or /similar | Append one suffix to the business detail path |
| GET | /business-categories, /business-subcategories, /business-sources | Observed filter values |
| GET | /locations/provinces, /locations/districts, /locations/communes | Census province codes and available source labels |
| GET | /supplier-candidates, /evaluation | Provisional wholesale discovery and offline comparison |
| GET | /matches | Ten candidate pairs per page with review history |
| POST | /matches/review | Send moc, osm and decision strings. Allowed decisions are VERIFIED_MATCH, MANUAL_REVIEW and REJECTED |
| POST | /competition-analysis, /market-intelligence, /location-intelligence | V3 Category input and separate mapped and registry objects |
| POST | /recommend, /compare-businesses | Existing Profile or Compare payloads with V4 evidence rules |

Try /api/v4/businesses/search?q=coffee&source=MoC&has_coordinates=false&page_size=10 or /api/v4/businesses/M1000000083. Filter by registration_id, province, district, commune, category, subcategory, registration_status, source, has_coordinates, location_precision, verification_status, match_status, registered_from and registered_to. Dates are ISO dates inclusive. fuzzy=true enables similarity for terms at least four characters long. Sort by id, name, province, registered_date or distance_m with asc or desc. Page numbering starts at 1 and page_size is limited to 100. Location searches validate coordinates against census geometry.

A normal search with an origin computes distances where available. Only nearby restricts radius. Use has_coordinates=false for the administrative cohort. Distances remain null without reliable points. HTTP 401 indicates service token failure, 403 review access denied, 404 unknown ID, 409 branch conflict and 422 invalid input.