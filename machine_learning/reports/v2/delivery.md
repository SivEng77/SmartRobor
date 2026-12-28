# Delivery and audit trail

Read [the measured results](../../docs/thesis/thesis_results.md), [source audit](../data_quality_report.md), [validation interpretation](../../docs/model_evaluation.md), [contract](../../docs/api/api_contract.md) and [launcher instructions](../../README.md).

## Original system

No Git repository was present. The prior service loaded processed tables once and scored budget, relative competition and preference. Its profile defaults could pair another province with Phnom Penh GPS. Its saved budget_score could disagree with recomputed costs. Notebook 12 and the original Python engine duplicated calculations. Notebook 13 verified five functional profiles, invalid inputs and timing without independent relevance labels. The four original classification comparisons were tied or nearly tied on accuracy. The original survey target reports a past outcome. Business type is a three-level survey code. Combining that label with individual mapped categories would require unsupported assumptions.

## Changes and preservation

Modified api/main.py, src/recommendation_engine.py and requirements.txt. Original copies and all six pickle artifacts remain under backups/original. The original datasets, 13 notebooks, existing reports and six models remain at their prior paths. Added api/v2.py, src financial, geographic, recommendation, risk, explanation and evaluation modules, config files, tests, scripts, notebooks 14–24, templates, versioned datasets and reports, documentation, environment and container definitions. See files.txt for the delivery inventory.

The legacy route now computes costs and budget score from current inputs. V2 validates census polygons, caches geographic searches, screens eligibility, separates unsupported evidence, and exposes unavailable predictions. Legacy scoring stays available for compatibility. The CSV profile remains a simulation. Financial inputs are recomputed through one engine. Survey imports require review. No trained deployment binary was created. See ../../models/v2/experiment.json for training parameters and hashes.

## Verification and next work

The PowerShell all task finished successfully. Original model recalc, 459 fold records, notebook execution, contract checks, survey template schema and local timings are recorded. Subsequent audit enrichment added census descriptions. Expanded tests are recorded in tests.xml. The workbook reopened with 27 fields, 16 validation rules and no observations. Its exported header freeze was absent. The Dart example passed static analysis. PHP, PostgreSQL migration and Docker runtime tests remain outstanding. No live application integration or research participant study occurred. See [future work](../../docs/thesis/future_work.md).