# Research and maintenance scripts

Run Python modules from the repository root. Use the [filename lookup](../docs/project/script_names.md) to translate an older command.

## Common tasks

| Task | Entry point |
|---|---|
| Archive research outputs | [archive_research_outputs.py](maintenance/archive_research_outputs.py) |
| Check the API locally | [run_api_smoke_tests.py](maintenance/run_api_smoke_tests.py) |
| Validate survey data | [import_survey.py](shared/import_survey.py) |
| Find example requests | [api_examples.py](shared/api_examples.py) |
| Regenerate study documents | [generate_study_docs.py](v7_7_2_research_validation/generate_study_docs.py) |
| Run the evaluation workflow | [run_e2e_and_generate_reports.py](v7_7_2_research_validation/run_e2e_and_generate_reports.py) |

## Business directory workflow

The [V4 testing guide](../docs/testing/v4_testing_guide.md) lists the complete rebuild order. A rebuild replaces local research outputs. Back up the existing data before running it.

1. [Extract business locations](v4_business_directory/extract_osm_businesses.py) from the OpenStreetMap snapshot.
2. [Build the directory](v4_business_directory/build_directory.py) using the [SQLite schema](v4_business_directory/business_directory_schema.sql).
3. [Audit source coverage and search](v4_business_directory/audit_sources_and_search.py).
4. [Train research models](v4_business_directory/train_models.py) and [evaluate activity similarity](v4_business_directory/evaluate_activity_similarity.py).
5. [Compare recommendations](v4_business_directory/compare_recommendations.py) and [build notebooks](v4_business_directory/build_notebooks.py).

## Research by release

| Release | Area | Scripts |
|---|---|---|
| 2 | [Market analysis](v2_market_analysis/) | [audit datasets](v2_market_analysis/audit_datasets.py) · [benchmark API](v2_market_analysis/benchmark_api.py) · [build notebooks](v2_market_analysis/build_notebooks.py) · [cluster market areas](v2_market_analysis/cluster_market_areas.py) · [evaluate baseline](v2_market_analysis/evaluate_baseline.py) · [generate figures](v2_market_analysis/generate_figures.py) · [train models](v2_market_analysis/train_models.py) |
| 3 | [Geospatial analysis](v3_geospatial_analysis/) | [analyze panel data](v3_geospatial_analysis/analyze_panel_data.py) · [audit datasets](v3_geospatial_analysis/audit_datasets.py) · [build notebooks](v3_geospatial_analysis/build_notebooks.py) · [build province profiles](v3_geospatial_analysis/build_province_profiles.py) · [compare recommendations](v3_geospatial_analysis/compare_recommendations.py) · [extract OSM features](v3_geospatial_analysis/extract_osm_features.py) · [record source provenance](v3_geospatial_analysis/record_source_provenance.py) |
| 4 | [Business directory](v4_business_directory/) | [audit sources and search](v4_business_directory/audit_sources_and_search.py) · [build directory](v4_business_directory/build_directory.py) · [build notebooks](v4_business_directory/build_notebooks.py) · [compare recommendations](v4_business_directory/compare_recommendations.py) · [evaluate activity similarity](v4_business_directory/evaluate_activity_similarity.py) · [extract OSM businesses](v4_business_directory/extract_osm_businesses.py) · [train models](v4_business_directory/train_models.py) |
| 5 | [Local assistant](v5_local_assistant/) | [build notebooks](v5_local_assistant/build_notebooks.py) · [evaluate assistant](v5_local_assistant/evaluate_assistant.py) · [export api examples](v5_local_assistant/export_api_examples.py) · [generate test prompts](v5_local_assistant/generate_test_prompts.py) · [summarize benchmarks](v5_local_assistant/summarize_benchmarks.py) · [train models](v5_local_assistant/train_models.py) |
| 5.1 | [Retrieval](v5_1_retrieval/) | [evaluate live assistant](v5_1_retrieval/evaluate_live_assistant.py) · [evaluate retrieval](v5_1_retrieval/evaluate_retrieval.py) |
| 6 | [Business advisor](v6_business_advisor/) | [build notebooks](v6_business_advisor/build_notebooks.py) · [evaluate advisor](v6_business_advisor/evaluate_advisor.py) · [generate evaluation reports](v6_business_advisor/generate_evaluation_reports.py) · [verify browser workflows](v6_business_advisor/verify_browser_workflows.py) |
| 6.5 | [Financial analysis](v6_5_financial_analysis/) | [audit dataset usage](v6_5_financial_analysis/audit_dataset_usage.py) · [build notebooks](v6_5_financial_analysis/build_notebooks.py) · [evaluate ranking](v6_5_financial_analysis/evaluate_ranking.py) · [extract financial observations](v6_5_financial_analysis/extract_financial_observations.py) · [train models](v6_5_financial_analysis/train_models.py) · [validate financial data](v6_5_financial_analysis/validate_financial_data.py) · [verify api endpoints](v6_5_financial_analysis/verify_api_endpoints.py) · [verify browser workflows](v6_5_financial_analysis/verify_browser_workflows.py) |
| 6.6 | [Recommendations](v6_6_recommendations/) | [build notebooks](v6_6_recommendations/build_notebooks.py) · [evaluate recommendations](v6_6_recommendations/evaluate_recommendations.py) · [verify browser workflows](v6_6_recommendations/verify_browser_workflows.py) |
| 7 | [Business planning](v7_business_planning/) | [build notebooks](v7_business_planning/build_notebooks.py) · [evaluate and export examples](v7_business_planning/evaluate_and_export_examples.py) · [verify browser workflows](v7_business_planning/verify_browser_workflows.py) |
| 7.1 | [Export validation](v7_1_export_validation/) | [build notebooks](v7_1_export_validation/build_notebooks.py) · [verify browser workflows](v7_1_export_validation/verify_browser_workflows.py) · [verify exports and models](v7_1_export_validation/verify_exports_and_models.py) |
| 7.2 | [Reliability](v7_2_reliability/) | [audit reliability](v7_2_reliability/audit_reliability.py) · [build notebooks](v7_2_reliability/build_notebooks.py) · [verify browser workflows](v7_2_reliability/verify_browser_workflows.py) |
| 7.3 | [Performance](v7_3_performance/) | [build notebooks](v7_3_performance/build_notebooks.py) · [run benchmarks](v7_3_performance/run_benchmarks.py) · [verify browser workflows](v7_3_performance/verify_browser_workflows.py) |
| 7.7 | [Human evaluation](v7_7_human_evaluation/) | [run E2E and generate reports](v7_7_human_evaluation/run_e2e_and_generate_reports.py) |
| 7.7.1 | [Pilot study](v7_7_1_pilot_study/) | [run E2E and generate reports](v7_7_1_pilot_study/run_e2e_and_generate_reports.py) |
| 7.7.2 | [Research validation](v7_7_2_research_validation/) | [generate study docs](v7_7_2_research_validation/generate_study_docs.py) · [run E2E and generate reports](v7_7_2_research_validation/run_e2e_and_generate_reports.py) |
