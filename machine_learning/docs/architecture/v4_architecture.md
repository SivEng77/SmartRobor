# SmartRobor V4

FastAPI serves the existing dashboard at /ui. V4 is an additive router. The default recommendation form uses V4 and offers V3. The playground retains its prior API contracts. All V4 endpoints run without external model calls.

## Data flow

1. scripts/v4_business_directory/extract_osm_businesses.py scans the source PBF for business tags, assigns census polygons and stores source IDs, permitted attributes and representative points. Private-access and disused features are excluded. The original PBF remains the geometry reference.
2. scripts/v4_business_directory/build_directory.py uses scripts/v4_business_directory/business_directory_schema.sql to create a fresh SQLite snapshot. It reads the MoC database through a read-only attachment. Each source record has one stable internal ID, multiple names and activity links. Candidate links do not merge source records.
3. The importer indexes administrative scope, activity groups, names and coordinates. registry_context materializes distinct registered company and category pairs. Candidate scores and administrator decisions remain separate. Existing review history is replayed before replacing the database. Use an offline maintenance window and back up the database before rebuilding. Investigate any orphaned review instead of dropping it.
4. api/v4.py reads paginated results. src/recommendation_engine_v4.py reuses V3 eligibility and geographic evidence. Research artifacts are never loaded in the request path.
5. Reports and restricted candidate samples stay outside the static asset allowlist. The user interface shows public business attributes. Keep the service local until publication rights and privacy have been assessed.

## Integration

Use the generated OpenAPI contract for Flutter, Java 21 and React. Keep source identifiers as strings. Structured ownership claims, supplier verification, products, category IDs and quotations are reserved in the schema. They are empty. Authorization and verified fulfillment locations must precede any marketplace deployment.