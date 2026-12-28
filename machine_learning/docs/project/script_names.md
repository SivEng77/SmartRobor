# Script filename lookup

The [script index](../../scripts/README.md) groups research tools by release and purpose. Paths below are relative to the project root. To run a Python module, replace each slash with a dot and omit the `.py` extension.

For example, the directory comparison command is now `python -m scripts.v4_business_directory.compare_recommendations`. It writes research results.

| Previous location | Current location | Earlier flat filename |
|---|---|---|
| `scripts/archive.py` | [scripts/maintenance/archive_research_outputs.py](../../scripts/maintenance/archive_research_outputs.py) | — |
| `scripts/audit.py` | [scripts/v2_market_analysis/audit_datasets.py](../../scripts/v2_market_analysis/audit_datasets.py) | — |
| `scripts/baseline.py` | [scripts/v2_market_analysis/evaluate_baseline.py](../../scripts/v2_market_analysis/evaluate_baseline.py) | — |
| `scripts/charts.py` | [scripts/v2_market_analysis/generate_figures.py](../../scripts/v2_market_analysis/generate_figures.py) | — |
| `scripts/cluster.py` | [scripts/v2_market_analysis/cluster_market_areas.py](../../scripts/v2_market_analysis/cluster_market_areas.py) | — |
| `scripts/evaluate.py` | [scripts/v2_market_analysis/benchmark_api.py](../../scripts/v2_market_analysis/benchmark_api.py) | — |
| `scripts/examples.py` | [scripts/shared/api_examples.py](../../scripts/shared/api_examples.py) | — |
| `scripts/import_survey.py` | [scripts/shared/import_survey.py](../../scripts/shared/import_survey.py) | — |
| `scripts/notebooks.py` | [scripts/v2_market_analysis/build_notebooks.py](../../scripts/v2_market_analysis/build_notebooks.py) | — |
| `scripts/smoke.py` | [scripts/maintenance/run_api_smoke_tests.py](../../scripts/maintenance/run_api_smoke_tests.py) | — |
| `scripts/train.py` | [scripts/v2_market_analysis/train_models.py](../../scripts/v2_market_analysis/train_models.py) | — |
| `scripts/v3/compare.py` | [scripts/v3_geospatial_analysis/compare_recommendations.py](../../scripts/v3_geospatial_analysis/compare_recommendations.py) | v3_compare.py |
| `scripts/v3/context.py` | [scripts/v3_geospatial_analysis/build_province_profiles.py](../../scripts/v3_geospatial_analysis/build_province_profiles.py) | v3_context.py |
| `scripts/v3/extract_osm.py` | [scripts/v3_geospatial_analysis/extract_osm_features.py](../../scripts/v3_geospatial_analysis/extract_osm_features.py) | v3_osm.py |
| `scripts/v3/inventory.py` | [scripts/v3_geospatial_analysis/audit_datasets.py](../../scripts/v3_geospatial_analysis/audit_datasets.py) | v3_inventory.py |
| `scripts/v3/panel.py` | [scripts/v3_geospatial_analysis/analyze_panel_data.py](../../scripts/v3_geospatial_analysis/analyze_panel_data.py) | v3_panel.py |
| `scripts/v3/research.py` | [scripts/v3_geospatial_analysis/build_notebooks.py](../../scripts/v3_geospatial_analysis/build_notebooks.py) | v3_research.py |
| `scripts/v3/sources.py` | [scripts/v3_geospatial_analysis/record_source_provenance.py](../../scripts/v3_geospatial_analysis/record_source_provenance.py) | v3_sources.py |
| `scripts/v4/build.py` | [scripts/v4_business_directory/build_directory.py](../../scripts/v4_business_directory/build_directory.py) | v4_build.py |
| `scripts/v4/compare.py` | [scripts/v4_business_directory/compare_recommendations.py](../../scripts/v4_business_directory/compare_recommendations.py) | v4_compare.py |
| `scripts/v4/extract_osm.py` | [scripts/v4_business_directory/extract_osm_businesses.py](../../scripts/v4_business_directory/extract_osm_businesses.py) | v4_osm.py |
| `scripts/v4/research.py` | [scripts/v4_business_directory/build_notebooks.py](../../scripts/v4_business_directory/build_notebooks.py) | v4_research.py |
| `scripts/v4/schema.sql` | [scripts/v4_business_directory/business_directory_schema.sql](../../scripts/v4_business_directory/business_directory_schema.sql) | v4.sql |
| `scripts/v4/similarity.py` | [scripts/v4_business_directory/evaluate_activity_similarity.py](../../scripts/v4_business_directory/evaluate_activity_similarity.py) | v4_similarity.py |
| `scripts/v4/sources.py` | [scripts/v4_business_directory/audit_sources_and_search.py](../../scripts/v4_business_directory/audit_sources_and_search.py) | v4_sources.py |
| `scripts/v4/train_models.py` | [scripts/v4_business_directory/train_models.py](../../scripts/v4_business_directory/train_models.py) | v4_ml.py |
| `scripts/v5/build_notebooks.py` | [scripts/v5_local_assistant/build_notebooks.py](../../scripts/v5_local_assistant/build_notebooks.py) | v5_notebooks.py |
| `scripts/v5/evaluate.py` | [scripts/v5_local_assistant/evaluate_assistant.py](../../scripts/v5_local_assistant/evaluate_assistant.py) | v5_eval.py |
| `scripts/v5/exports.py` | [scripts/v5_local_assistant/export_api_examples.py](../../scripts/v5_local_assistant/export_api_examples.py) | v5_exports.py |
| `scripts/v5/questions.py` | [scripts/v5_local_assistant/generate_test_prompts.py](../../scripts/v5_local_assistant/generate_test_prompts.py) | v5_questions.py |
| `scripts/v5/summary.py` | [scripts/v5_local_assistant/summarize_benchmarks.py](../../scripts/v5_local_assistant/summarize_benchmarks.py) | v5_summary.py |
| `scripts/v5/train_models.py` | [scripts/v5_local_assistant/train_models.py](../../scripts/v5_local_assistant/train_models.py) | v5_ml.py |
| `scripts/v5_1/evaluate.py` | [scripts/v5_1_retrieval/evaluate_live_assistant.py](../../scripts/v5_1_retrieval/evaluate_live_assistant.py) | v51_eval.py |
| `scripts/v5_1/retrieval.py` | [scripts/v5_1_retrieval/evaluate_retrieval.py](../../scripts/v5_1_retrieval/evaluate_retrieval.py) | v51_retrieval.py |
| `scripts/v6/browser_checks.py` | [scripts/v6_business_advisor/verify_browser_workflows.py](../../scripts/v6_business_advisor/verify_browser_workflows.py) | v6_browser.py |
| `scripts/v6/delivery.py` | [scripts/v6_business_advisor/generate_evaluation_reports.py](../../scripts/v6_business_advisor/generate_evaluation_reports.py) | v6_delivery.py |
| `scripts/v6/evaluate.py` | [scripts/v6_business_advisor/evaluate_advisor.py](../../scripts/v6_business_advisor/evaluate_advisor.py) | v6_eval.py |
| `scripts/v6/research.py` | [scripts/v6_business_advisor/build_notebooks.py](../../scripts/v6_business_advisor/build_notebooks.py) | v6_research.py |
| `scripts/v6_5/audit.py` | [scripts/v6_5_financial_analysis/audit_dataset_usage.py](../../scripts/v6_5_financial_analysis/audit_dataset_usage.py) | v65_audit.py |
| `scripts/v6_5/browser_checks.py` | [scripts/v6_5_financial_analysis/verify_browser_workflows.py](../../scripts/v6_5_financial_analysis/verify_browser_workflows.py) | v65_browser.py |
| `scripts/v6_5/build_notebooks.py` | [scripts/v6_5_financial_analysis/build_notebooks.py](../../scripts/v6_5_financial_analysis/build_notebooks.py) | v65_notebooks.py |
| `scripts/v6_5/evaluate_ranking.py` | [scripts/v6_5_financial_analysis/evaluate_ranking.py](../../scripts/v6_5_financial_analysis/evaluate_ranking.py) | v65_rank.py |
| `scripts/v6_5/extract.py` | [scripts/v6_5_financial_analysis/extract_financial_observations.py](../../scripts/v6_5_financial_analysis/extract_financial_observations.py) | v65_extract.py |
| `scripts/v6_5/http_checks.py` | [scripts/v6_5_financial_analysis/verify_api_endpoints.py](../../scripts/v6_5_financial_analysis/verify_api_endpoints.py) | v65_http.py |
| `scripts/v6_5/quality.py` | [scripts/v6_5_financial_analysis/validate_financial_data.py](../../scripts/v6_5_financial_analysis/validate_financial_data.py) | v65_quality.py |
| `scripts/v6_5/train_models.py` | [scripts/v6_5_financial_analysis/train_models.py](../../scripts/v6_5_financial_analysis/train_models.py) | v65_ml.py |
| `scripts/v6_6/browser_checks.py` | [scripts/v6_6_recommendations/verify_browser_workflows.py](../../scripts/v6_6_recommendations/verify_browser_workflows.py) | v66_browser.py |
| `scripts/v6_6/build_notebooks.py` | [scripts/v6_6_recommendations/build_notebooks.py](../../scripts/v6_6_recommendations/build_notebooks.py) | v66_notebooks.py |
| `scripts/v6_6/evaluate.py` | [scripts/v6_6_recommendations/evaluate_recommendations.py](../../scripts/v6_6_recommendations/evaluate_recommendations.py) | v66_eval.py |
| `scripts/v7/browser_checks.py` | [scripts/v7_business_planning/verify_browser_workflows.py](../../scripts/v7_business_planning/verify_browser_workflows.py) | v7_browser.py |
| `scripts/v7/build_notebooks.py` | [scripts/v7_business_planning/build_notebooks.py](../../scripts/v7_business_planning/build_notebooks.py) | v7_notebooks.py |
| `scripts/v7/evaluate_and_export_examples.py` | [scripts/v7_business_planning/evaluate_and_export_examples.py](../../scripts/v7_business_planning/evaluate_and_export_examples.py) | v7_eval_and_examples.py |
| `scripts/v7_1/browser_checks.py` | [scripts/v7_1_export_validation/verify_browser_workflows.py](../../scripts/v7_1_export_validation/verify_browser_workflows.py) | v71_browser.py |
| `scripts/v7_1/build_notebooks.py` | [scripts/v7_1_export_validation/build_notebooks.py](../../scripts/v7_1_export_validation/build_notebooks.py) | v71_notebooks.py |
| `scripts/v7_1/verify.py` | [scripts/v7_1_export_validation/verify_exports_and_models.py](../../scripts/v7_1_export_validation/verify_exports_and_models.py) | v71_verify_all.py |
| `scripts/v7_2/browser_checks.py` | [scripts/v7_2_reliability/verify_browser_workflows.py](../../scripts/v7_2_reliability/verify_browser_workflows.py) | v72_browser.py |
| `scripts/v7_2/build_notebooks.py` | [scripts/v7_2_reliability/build_notebooks.py](../../scripts/v7_2_reliability/build_notebooks.py) | v72_notebooks.py |
| `scripts/v7_2/verify.py` | [scripts/v7_2_reliability/audit_reliability.py](../../scripts/v7_2_reliability/audit_reliability.py) | v72_verify_all.py |
| `scripts/v7_3/benchmarks.py` | [scripts/v7_3_performance/run_benchmarks.py](../../scripts/v7_3_performance/run_benchmarks.py) | v73_benchmarks.py |
| `scripts/v7_3/browser_checks.py` | [scripts/v7_3_performance/verify_browser_workflows.py](../../scripts/v7_3_performance/verify_browser_workflows.py) | v73_browser.py |
| `scripts/v7_3/build_notebooks.py` | [scripts/v7_3_performance/build_notebooks.py](../../scripts/v7_3_performance/build_notebooks.py) | build_v73_notebooks.py |
| `scripts/v7_7/run_e2e_and_reports.py` | [scripts/v7_7_human_evaluation/run_e2e_and_generate_reports.py](../../scripts/v7_7_human_evaluation/run_e2e_and_generate_reports.py) | run_v77_e2e_and_reports.py |
| `scripts/v7_7_1/run_e2e_and_reports.py` | [scripts/v7_7_1_pilot_study/run_e2e_and_generate_reports.py](../../scripts/v7_7_1_pilot_study/run_e2e_and_generate_reports.py) | run_v771_full_e2e_and_reports.py |
| `scripts/v7_7_2/generate_docs.py` | [scripts/v7_7_2_research_validation/generate_study_docs.py](../../scripts/v7_7_2_research_validation/generate_study_docs.py) | generate_v772_docs.py |
| `scripts/v7_7_2/run_e2e_and_reports.py` | [scripts/v7_7_2_research_validation/run_e2e_and_generate_reports.py](../../scripts/v7_7_2_research_validation/run_e2e_and_generate_reports.py) | run_v772_full_e2e_and_reports.py |
| `tests/browser_dashboard.py` | [tests/browser/verify_dashboard.py](../../tests/browser/verify_dashboard.py) | — |
| `tests/browser_locations.py` | [tests/browser/verify_location_search.py](../../tests/browser/verify_location_search.py) | — |
| `tests/browser_review_v4.py` | [tests/browser/verify_directory_review_v4.py](../../tests/browser/verify_directory_review_v4.py) | — |
| `tests/browser_v4.py` | [tests/browser/verify_business_directory_v4.py](../../tests/browser/verify_business_directory_v4.py) | — |
| `tests/browser_v5.py` | [tests/browser/verify_local_assistant_v5.py](../../tests/browser/verify_local_assistant_v5.py) | — |
| `tests/browser_v51.py` | [tests/browser/verify_local_assistant_v5_1.py](../../tests/browser/verify_local_assistant_v5_1.py) | — |
