# SmartRobor AI V4 · Research delivery

## English summary

The directory now exposes all 30,874 company records from the available Ministry of Commerce snapshot, including the four with unknown administrative locations. There are 30,776 registered, 96 archived and two dissolved companies. All have Khmer and English names. None has a GPS field. Separate mapped features can be linked through authorized decisions. The 49,008 directory entries are source records and may describe overlapping businesses.

| Observation | Result |
|---|---:|
| MoC activity rows | 120,009 |
| Companies with activities | 30,858 |
| Missing activities | 16 |
| Distinct activity codes | 1,007 |
| Companies with supported provisional groups | 21,325 (69.1%) |
| Unclassified companies retained | 9,549 |
| Companies with province, district and commune | 30,870 |
| Province coverage | 25 of 25 |
| OSM business features inside census boundaries | 18,134 |
| Flagged possible OSM duplicates | 41 |
| Candidate pairs | 166 |
| High-confidence candidates / standard review | 29 / 137 |
| Verified pairs | 0 |
| Source records without a candidate | 48,718 |

The PBF pass on the 18 December 2026 snapshot found 18,402 selected features, including 268 outside the census boundaries. The in-bound directory retains flagged duplicate records for traceability. The V4 radius metric excludes flagged duplicates. The MoC and OSM totals must not be combined into a single count of competitors. © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright).

## សេចក្ដីសង្ខេបជាភាសាខ្មែរ

ប្រព័ន្ធ SmartRobor AI V4 អាចស្វែងរកក្រុមហ៊ុនចំនួន ៣០,៨៧៤ តាមឈ្មោះជាភាសាខ្មែរ ភាសាអង់គ្លេស ឬលេខចុះបញ្ជី។ ក្នុងនោះ ក្រុមហ៊ុនចំនួន ៣០,៧៧៦ មានស្ថានភាពបានចុះបញ្ជី។ ទិន្នន័យនេះជាផ្នែកមួយនៃបញ្ជីពាណិជ្ជកម្ម។ ការចុះបញ្ជីមិនបញ្ជាក់ថាអាជីវកម្មកំពុងដំណើរការទេ។

ក្រុមហ៊ុនទាំងនេះគ្មានកូអរដោនេ GPS ក្នុងទិន្នន័យប្រភព។ ប្រព័ន្ធមិនបង្កើតចំណុចលើផែនទី ឬចម្ងាយសម្រាប់ក្រុមហ៊ុនទាំងនេះទេ។ ទីតាំងអាជីវកម្មចំនួន ១៨,១៣៤ ពី OpenStreetMap ត្រូវបានបង្ហាញដាច់ដោយឡែក។ គូដែលអាចត្រូវគ្នាចំនួន ១៦៦ ត្រូវការការផ្ទៀងផ្ទាត់។ មិនទាន់មានគូណាមួយត្រូវបានអនុម័តទេ។

ការសាកល្បងលើទីក្រុងផ្សេងបង្ហាញថាលទ្ធផលព្យាករណ៍ប្រាក់ចំណេញមិនទាន់មានភាពជឿជាក់គ្រប់គ្រាន់។ ការព្យាករណ៍សម្រាប់អាជីវកម្មមុនពេលបើកនៅតែបិទ។ ការគណនាចំណាយជាការក្លែងធ្វើសម្រាប់ការស្រាវជ្រាវ។

## Learning and recommendations

| Existing-firm classifier | Random pooled ROC-AUC | Held-out city pooled ROC-AUC |
|---|---:|---:|
| Logistic regression | 0.882 | 0.233 |
| Decision tree | 0.873 | 0.331 |
| Random forest | 0.918 | 0.237 |
| Extra Trees | 0.910 | 0.217 |
| XGBoost | 0.918 | 0.420 |

See [actual run metrics](model_comparison.csv) and [within-city diagnostic results](city_shift.csv). The temporal headcount logistic model achieved 0.632 ROC-AUC and zero positive recall at 0.5. The strongest internal grid silhouette was 0.197. These are research-only results. Independent category and pair labels were unavailable. The 150-row evaluation sample awaits independent annotation.

Across 50 paired scenarios, V3 and V4 agreed on the first choice 45 times. With USD 5,000 and a cafe preference at the Kampong Chhnang reference, V3 ranked clothes first and V4 ranked cafe first. Costs are simulated. Scores express relative evidence under different weights. No observed success labels validate ranking utility.

## Project map

- api/v4.py, src/directory.py and src/recommendation_engine_v4.py implement API, normalization, registry context and scoring. config/v4.json holds weights and candidate thresholds.
- scripts/v4.sql and scripts/v4_*.py cover migration, PBF, imports, reconciliation, experiments, comparison and notebook generation. datasets/v4 contains the local database and business extract.
- web/js/directory.js, web/js/app.js, web/js/api.js, web/css/style.css and api/dashboard.py integrate the existing UI. api/main.py mounts the router. Original service files are backed up under backups/pre-v4-20261223.
- models/v4 holds 19 research artifacts and metadata. Twelve new executed notebooks follow the preserved 36. Reports, charts and methodology live in reports/v4 and docs.
- tests/test_v4.py and two new Chrome scripts cover V4. Legacy browser scripts select V3 explicitly. Dependencies, Docker inclusion rules, README and progress records were updated.

## Readiness

Suitable for supervised local exploration. Before deployment, obtain independent labels, assess licensing and privacy, validate real costs and geographic transfer, and implement identity-based access controls. The PostGIS migration is a design draft. No V5, LLM, RAG, marketplace purchasing or external AI dependency was added.

See the [test results](test_results.md), [reproduction guide](../../docs/testing/v4_testing_guide.md), [audit](moc_dataset_audit.md) and [methodology](../../docs/advanced_ml_methodology.md).