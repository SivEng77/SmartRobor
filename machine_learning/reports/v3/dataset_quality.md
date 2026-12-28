# Source quality and exclusions

## Chain of custody

The available Downloads archive SmartRobor-Cambodia-All (1).zip has SHA-256 dbb7aa6fc48e2152ac5076d6752c07d2a901346b36affc95a71d21eec13c90e8. The requested (1)(1) file was absent from the project, Downloads and attachment paths. Equality remains unknown. See [recursive archive manifest](archive_manifest.csv), [file digests](file_hashes.csv), [table utilization](dataset_utilization.csv), [survey and field metadata](feature_inventory.csv) and [documentation index](documentation.csv). Nested ZIP members were read through ZIP CRC checks and hashed. Extracted scripts were never run. Keep record-level material private.

Inventory counts overlap. Missing cells count parsed nulls including structural blanks and exclude numeric survey refusal codes. Legacy Stata text can fall back to Latin-1. Check original questionnaires before translating labels. The inventory lists 52 tables and extracts, including samples, QC tables, templates and processed files. Unknown observation years stay blank.

## Survey populations and units

The 2007 survey has 502 rows. Formal 2013, 2016 and 2023 have 472, 373 and 519 rows. Informal 2013 and 2024 have 303 and 1,759 rows. [Historical diagnostics](historical.csv) are unweighted and instrument-specific. The older regular-worker and start-up questions are separate. The informal 2024 d4 measures last-month sales. Formal d2 measures annual sales. No monthly-to-annual extrapolation or formal/informal pooling was used.

The 845-row early panel overlaps the 1,364-row panel. Only the latter supplies matched changes. Panel notes identify panelid across waves. The script checks uniqueness within each year. Employment uses positive l1 permanent full-time headcounts. k30 uses access-to-finance severity 0–4. m1a is categorical. See [reported obstacles](obstacles.csv) and [follow-up outcomes](followup.csv). Code 616 explicitly identifies 19 discontinued firms. Unreachable, absent and untraced cases have no assumed closure label.

Among 131 matched firms in 2013–16 the median headcount change was −3. Among 106 matched firms in 2016–23 it was −1. The latter pair has a median nominal change of −245,700,000 in the panel's reported annual sales units using _2016_2023_d2. This is a raw native-unit diagnostic with no inflation or currency adjustment. Confirm collection currencies before economic interpretation. No comparable 2013 sales value was imputed. Survivorship, survey redesign, attrition and the unequal intervals limit comparisons.

## Census and registry

[Dictionary review](dictionary_review.csv) checks all 339 entries. 318 rows have case-insensitive field matches. Duplicate identifiers and unmatched fields need review. Missing dashes remain null. The older CSV agrees with SQLite on all province establishment totals. The 25 profiles contain 753,670 establishments, ownership nationality, premises, persons engaged, concentration and average persons engaged per establishment. These tables provide no reliable detailed industry by province crosswalk. Premises types do not establish sectors or customer demand.

SQLite and Excel have matching company ID multiplicities and matching activity row multisets. All ten sample company IDs overlap. Use 30,874 companies once. Of these, 30,858 have at least one linked row among 120,009 activities. All 16 unlinked IDs matched the supplied list. Four companies lack province. The scraper records one completed search. Provincial, district and commune proportions therefore describe a partial registry only. No operating status is inferred from an office or a missing link.

[Mapping](activity_mapping.csv) groups prefixes 561, 551, 452, 862 and 563 into candidate restaurant, hotel, vehicle repair, clinic and café sectors. Accommodation, beverage and medical activities can cover multiple formats. Every assignment requires review. Companies count once per sector and can occur in several sectors. Shares use distinct companies in the same administrative group. No unreviewed sector influences suitability. [National legal-form statistics](national_trends.csv) have missing partnership counts in 2022 and 2023. They cannot establish provincial category trends. [Registry dates](registry_trends.csv) describe the collected sample.

## Geographic coverage

© OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright), PBF snapshot 18 December 2026. Scanned 5,792,245 nodes, 759,617 ways and 2,034 relations. Pyosmium assembled 492,047 areas. Tagged nodes, way geometries and assembled areas use original n/w/r identifiers. Area geometry supersedes the same closed way. Non-area relations are not treated as point businesses. One geometry failed. See [extraction log](osm.json).

The local osm.csv.gz retains 240,200 selected objects with tags, WKB, representative coordinates and duplicate flags. The index uses 229,056 after the province mask and duplicate filter, including 203,628 road records. Exact normalized names of the same type within 20 m yielded 54 possible duplicates. This heuristic can merge adjacent branches or miss unnamed sites. One primary type per feature, area representative points and way midpoints simplify multi-use sites and long roads. No traffic volumes, routing times or verified access are inferred. The legacy 18,067-row POI sample remains separate and is never added to these counts. Zero means no mapped evidence in this extract.
