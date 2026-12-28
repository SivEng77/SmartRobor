# SmartRobor AI — Organized Research Notebooks Index (169 Notebooks)

All **167** preserved notebooks (`01`–`159` V1–V7.4.1 + `160`–`162` V7.5.0 + `163`–`164` V7.5.1 + `165`–`167` V7.6.0) plus **2** consolidated **V7.6.1** Conversational Reliability, 7-Layer Memory, Corrected Graded Document-ID RAG & 100-Question Live `qwen3:4b` evaluation notebooks (`168`–`169`) are preserved intact, 100% portable (`src/core/paths.py`, `0` hardcoded paths), and organized into **12 numbered research categories**.

**Jupyter Kernel:** `smartrobor-ai-research` (`D:\AI-Research\.venv\Scripts\python.exe`)

## Recommended Reading Order for Thesis Review

000. **V7.6.1 Conversational Reliability, Corrected RAG & Live Qwen3 (Latest):** `10_llm_and_rag/168_conversation_memory_reliability.ipynb` → `11_system_evaluation/169_corrected_rag_and_llm_evaluation.ipynb` (executed & verified: `22/22` Khmer range & compound magnitudes, `734` unique bilingual cases `96.73%` / `96.12%` holdout, strict entity FP audit + `កែប`/`កែប្រែ` fix `406/406`, 7-layer memory `77/80` = `96.25%` across `80` distinct 5–20 turn scenarios, `260`-query graded Document-ID RAG contrasting `Keyword Hit@5` vs true `Recall@5`/`NDCG@5`, `100` live GTX 1660 Ti `qwen3:4b` questions `99/100` `LLM_GENERATED` at `58.85 tok/s`, `22/22` zero-import financial oracle, `17/18` claim checks, and `510`-profile regression)
00. **V7.6.0 Conversational AI, Khmer NLP & 5-Method Hybrid RAG (Baseline):** `10_llm_and_rag/165_khmer_nlu_and_entity_extraction.ipynb` → `10_llm_and_rag/166_hybrid_rag_retrieval_evaluation.ipynb` → `11_system_evaluation/167_conversational_ai_quality_evaluation.ipynb`
0. **V7.5.1 Coverage, Low-Capital, MMR Diversity & 510-Profile Holdout Verification:** `09_recommendation_system/163_recommendation_coverage_analysis.ipynb` → `11_system_evaluation/164_personalization_and_holdout_evaluation.ipynb` (executed & verified: 88 zero-result root causes, 52-context catalog across 8 tiers, owned-equipment deductions, `PASS`/`FAIL`/`NOT_APPLICABLE` corrected evaluation across 250 regression + 260 frozen holdout profiles, full 250×3 stability, MMR diversity, and claim-level evidence audit)
0b. **V7.5.0 Personalized Recommendation & Decision-Support Baseline:** `09_recommendation_system/160_recommendation_methodology.ipynb` → `11_system_evaluation/161_recommendation_evaluation.ipynb` → `08_financial_analysis/162_market_and_financial_intelligence.ipynb`

1. **V7.4.1 Verified ML Research & Data Quality (Latest):** `02_data_preparation/156_world_bank_data_quality_audit.ipynb` → `05_model_training/157_feature_engineering_and_model_comparison.ipynb` → `06_model_evaluation/158_geographic_generalization_validation.ipynb` → `12_thesis_results/159_final_ml_research_findings.ipynb` (updated & executed for V7.4.1: genuine `5×2` repeated nested CV, `positive_prevalence` vs `TPR==Recall`, `168/168` verified confusion matrices)

2. **V7.3 System Results:** `12_thesis_results/155_v73_final_research_results.ipynb`

3. **Khmer NLU & Conversation Memory:** `10_llm_and_rag/143_advanced_khmer_nlu.ipynb` & `10_llm_and_rag/144_conversation_intelligence.ipynb`

4. **15-Factor Recommendations & Diversity:** `09_recommendation_system/148_recommendation_personalization.ipynb`

5. **Cambodian Data & MoC FTS5 Speedup:** `01_data_collection/146_cambodian_data_intelligence.ipynb`

6. **Financial Consistency & Excel COM Validation:** `08_financial_analysis/122_excel_recalculation_validation.ipynb` & `08_financial_analysis/151_financial_intelligence.ipynb`

7. **Local LLM, RAG & Self-Checking:** `10_llm_and_rag/142_local_llm_reliability.ipynb`, `10_llm_and_rag/149_hybrid_rag_optimization.ipynb`, `10_llm_and_rag/150_ai_grounding_validation.ipynb`

8. **Performance & 50-User Concurrency:** `11_system_evaluation/152_ai_performance_benchmark.ipynb` & `11_system_evaluation/153_concurrent_session_evaluation.ipynb`


## Category Summary

| Category Folder | Notebooks | Focus |
|---|---:|---|
| [`01_data_collection/`](01_data_collection/) | 9 | Dataset inventories, MoC/OSM extraction, surveys, 115-category catalog |
| [`02_data_preparation/`](02_data_preparation/) | 11 | Data quality audits, normalization, entity matching, activity classification, V7.4 ISBS audit (`156`) |
| [`03_exploratory_analysis/`](03_exploratory_analysis/) | 9 | EDA, World Bank panel, MoC/market/entrepreneur profile analysis |
| [`04_feature_engineering/`](04_feature_engineering/) | 4 | Feature engineering & Economic Census feature creation |
| [`05_model_training/`](05_model_training/) | 9 | Random Forest, Decision Tree, XGBoost, LightGBM, CatBoost, V7.4 8-algorithm comparison (`157`) |
| [`06_model_evaluation/`](06_model_evaluation/) | 9 | Model validation, LOCO geographic generalization, XAI, V7.4 geographic audit (`158`) |
| [`07_geospatial_analysis/`](07_geospatial_analysis/) | 9 | Cambodia geospatial analysis, competitor proximity, clustering, suppliers |
| [`08_financial_analysis/`](08_financial_analysis/) | 18 | Startup costs, break-even, 12-month cash flow, stress testing, Excel COM validation, V7.5 market & financial intelligence (`162`) |
| [`09_recommendation_system/`](09_recommendation_system/) | 27 | V1–V7.5.1 recommendation engines, 15-factor personalization, V7.5 methodology (`160`), V7.5.1 coverage & low-capital analysis (`163`), business planning |
| [`10_llm_and_rag/`](10_llm_and_rag/) | 33 | Multilingual E5 embeddings, Hybrid RAG, Khmer NLU, Qwen3 4B, self-checking, V7.6.0 (`165`, `166`) & V7.6.1 7-Layer Memory & Khmer Reliability (`168`) |
| [`11_system_evaluation/`](11_system_evaluation/) | 19 | Audits, latency benchmarks, 1–50 user concurrency, V7.5 (`161`), V7.5.1 (`164`), V7.6.0 (`167`), V7.6.1 Corrected RAG & 100-Q Live Qwen3 (`169`), export & E2E QA |
| [`12_thesis_results/`](12_thesis_results/) | 12 | Versioned final thesis research results & V7.4 final ML findings (`159`) |
| **TOTAL** | **169** | **167 preserved notebooks (`01`–`167`) + 2 V7.6.1 consolidated notebooks (`168`–`169`)** |


### `01_data_collection/` (9 notebooks)
- [`25_complete_dataset_inventory.ipynb`](01_data_collection/25_complete_dataset_inventory.ipynb)
- [`30_advanced_openstreetmap_extraction.ipynb`](01_data_collection/30_advanced_openstreetmap_extraction.ipynb)
- [`41_unified_business_directory.ipynb`](01_data_collection/41_unified_business_directory.ipynb)
- [`71_business_category_expansion.ipynb`](01_data_collection/71_business_category_expansion.ipynb)
- [`81_complete_dataset_utilization.ipynb`](01_data_collection/81_complete_dataset_utilization.ipynb)
- [`85_business_survey_analysis.ipynb`](01_data_collection/85_business_survey_analysis.ipynb)
- [`132_dataset_utilization.ipynb`](01_data_collection/132_dataset_utilization.ipynb)
- [`145_business_knowledge_catalog.ipynb`](01_data_collection/145_business_knowledge_catalog.ipynb)
- [`146_cambodian_data_intelligence.ipynb`](01_data_collection/146_cambodian_data_intelligence.ipynb)

### `02_data_preparation/` (11 notebooks)
- [`14_dataset_quality_audit.ipynb`](02_data_preparation/14_dataset_quality_audit.ipynb)
- [`32_dataset_integration.ipynb`](02_data_preparation/32_dataset_integration.ipynb)
- [`37_moc_dataset_audit.ipynb`](02_data_preparation/37_moc_dataset_audit.ipynb)
- [`38_business_name_normalization.ipynb`](02_data_preparation/38_business_name_normalization.ipynb)
- [`39_business_category_classification.ipynb`](02_data_preparation/39_business_category_classification.ipynb)
- [`40_business_entity_resolution.ipynb`](02_data_preparation/40_business_entity_resolution.ipynb)
- [`50_knowledge_base_preparation.ipynb`](02_data_preparation/50_knowledge_base_preparation.ipynb)
- [`82_data_quality_optimization.ipynb`](02_data_preparation/82_data_quality_optimization.ipynb)
- [`83_business_taxonomy_mapping.ipynb`](02_data_preparation/83_business_taxonomy_mapping.ipynb)
- [`98_business_activity_classification.ipynb`](02_data_preparation/98_business_activity_classification.ipynb)
- [`156_world_bank_data_quality_audit.ipynb`](02_data_preparation/156_world_bank_data_quality_audit.ipynb)

### `03_exploratory_analysis/` (9 notebooks)
- [`01_data_exploration.ipynb`](03_exploratory_analysis/01_data_exploration.ipynb)
- [`06_business_analysis.ipynb`](03_exploratory_analysis/06_business_analysis.ipynb)
- [`11_market_analysis.ipynb`](03_exploratory_analysis/11_market_analysis.ipynb)
- [`26_historical_business_analysis.ipynb`](03_exploratory_analysis/26_historical_business_analysis.ipynb)
- [`27_world_bank_panel_analysis.ipynb`](03_exploratory_analysis/27_world_bank_panel_analysis.ipynb)
- [`29_moc_business_intelligence.ipynb`](03_exploratory_analysis/29_moc_business_intelligence.ipynb)
- [`67_entrepreneur_profile_analysis.ipynb`](03_exploratory_analysis/67_entrepreneur_profile_analysis.ipynb)
- [`107_business_profile_integration.ipynb`](03_exploratory_analysis/107_business_profile_integration.ipynb)
- [`108_market_research_generation.ipynb`](03_exploratory_analysis/108_market_research_generation.ipynb)

### `04_feature_engineering/` (4 notebooks)
- [`05_feature_engineering.ipynb`](04_feature_engineering/05_feature_engineering.ipynb)
- [`15_advanced_feature_engineering.ipynb`](04_feature_engineering/15_advanced_feature_engineering.ipynb)
- [`28_economic_census_feature_engineering.ipynb`](04_feature_engineering/28_economic_census_feature_engineering.ipynb)
- [`86_advanced_feature_engineering.ipynb`](04_feature_engineering/86_advanced_feature_engineering.ipynb)

### `05_model_training/` (9 notebooks)
- [`02_random_forest.ipynb`](05_model_training/02_random_forest.ipynb)
- [`03_decision_tree.ipynb`](05_model_training/03_decision_tree.ipynb)
- [`04_xgboost.ipynb`](05_model_training/04_xgboost.ipynb)
- [`16_advanced_model_training.ipynb`](05_model_training/16_advanced_model_training.ipynb)
- [`17_hyperparameter_optimization.ipynb`](05_model_training/17_hyperparameter_optimization.ipynb)
- [`43_advanced_tabular_ml.ipynb`](05_model_training/43_advanced_tabular_ml.ipynb)
- [`87_ml_algorithm_comparison.ipynb`](05_model_training/87_ml_algorithm_comparison.ipynb)
- [`147_advanced_ml_research.ipynb`](05_model_training/147_advanced_ml_research.ipynb)
- [`157_feature_engineering_and_model_comparison.ipynb`](05_model_training/157_feature_engineering_and_model_comparison.ipynb)

### `06_model_evaluation/` (9 notebooks)
- [`13_model_validation.ipynb`](06_model_evaluation/13_model_validation.ipynb)
- [`18_advanced_model_validation.ipynb`](06_model_evaluation/18_advanced_model_validation.ipynb)
- [`19_explainable_ai.ipynb`](06_model_evaluation/19_explainable_ai.ipynb)
- [`35_geographic_validation.ipynb`](06_model_evaluation/35_geographic_validation.ipynb)
- [`44_ml_model_evaluation.ipynb`](06_model_evaluation/44_ml_model_evaluation.ipynb)
- [`88_geographic_generalization.ipynb`](06_model_evaluation/88_geographic_generalization.ipynb)
- [`101_machine_learning_usage_audit.ipynb`](06_model_evaluation/101_machine_learning_usage_audit.ipynb)
- [`133_ml_reliability_evaluation.ipynb`](06_model_evaluation/133_ml_reliability_evaluation.ipynb)
- [`158_geographic_generalization_validation.ipynb`](06_model_evaluation/158_geographic_generalization_validation.ipynb)

### `07_geospatial_analysis/` (9 notebooks)
- [`07_geographic_analysis.ipynb`](07_geospatial_analysis/07_geographic_analysis.ipynb)
- [`08_competitor_analysis.ipynb`](07_geospatial_analysis/08_competitor_analysis.ipynb)
- [`09_business_clustering.ipynb`](07_geospatial_analysis/09_business_clustering.ipynb)
- [`20_geospatial_intelligence.ipynb`](07_geospatial_analysis/20_geospatial_intelligence.ipynb)
- [`31_geographic_demand_proxy_analysis.ipynb`](07_geospatial_analysis/31_geographic_demand_proxy_analysis.ipynb)
- [`42_geographic_business_coverage.ipynb`](07_geospatial_analysis/42_geographic_business_coverage.ipynb)
- [`45_hybrid_competitor_analysis.ipynb`](07_geospatial_analysis/45_hybrid_competitor_analysis.ipynb)
- [`75_supplier_matching.ipynb`](07_geospatial_analysis/75_supplier_matching.ipynb)
- [`115_supplier_planning.ipynb`](07_geospatial_analysis/115_supplier_planning.ipynb)

### `08_financial_analysis/` (17 notebooks)
- [`10_investment_budget.ipynb`](08_financial_analysis/10_investment_budget.ipynb)
- [`21_financial_feasibility_engine.ipynb`](08_financial_analysis/21_financial_feasibility_engine.ipynb)
- [`70_financial_intelligence.ipynb`](08_financial_analysis/70_financial_intelligence.ipynb)
- [`72_business_simulation.ipynb`](08_financial_analysis/72_business_simulation.ipynb)
- [`73_financial_stress_testing.ipynb`](08_financial_analysis/73_financial_stress_testing.ipynb)
- [`74_explainable_risk_assessment.ipynb`](08_financial_analysis/74_explainable_risk_assessment.ipynb)
- [`84_financial_dataset_expansion.ipynb`](08_financial_analysis/84_financial_dataset_expansion.ipynb)
- [`92_financial_sensitivity_analysis.ipynb`](08_financial_analysis/92_financial_sensitivity_analysis.ipynb)
- [`99_financial_validation.ipynb`](08_financial_analysis/99_financial_validation.ipynb)
- [`100_financial_data_expansion.ipynb`](08_financial_analysis/100_financial_data_expansion.ipynb)
- [`112_financial_projection.ipynb`](08_financial_analysis/112_financial_projection.ipynb)
- [`113_cash_flow_analysis.ipynb`](08_financial_analysis/113_cash_flow_analysis.ipynb)
- [`114_financial_stress_testing.ipynb`](08_financial_analysis/114_financial_stress_testing.ipynb)
- [`121_financial_formula_verification.ipynb`](08_financial_analysis/121_financial_formula_verification.ipynb)
- [`122_excel_recalculation_validation.ipynb`](08_financial_analysis/122_excel_recalculation_validation.ipynb)
- [`136_financial_consistency.ipynb`](08_financial_analysis/136_financial_consistency.ipynb)
- [`151_financial_intelligence.ipynb`](08_financial_analysis/151_financial_intelligence.ipynb)

### `09_recommendation_system/` (25 notebooks)
- [`12_recommendation_engine.ipynb`](09_recommendation_system/12_recommendation_engine.ipynb)
- [`22_hybrid_recommendation_engine.ipynb`](09_recommendation_system/22_hybrid_recommendation_engine.ipynb)
- [`23_recommendation_evaluation.ipynb`](09_recommendation_system/23_recommendation_evaluation.ipynb)
- [`33_recommendation_engine_v3.ipynb`](09_recommendation_system/33_recommendation_engine_v3.ipynb)
- [`34_recommendation_comparison.ipynb`](09_recommendation_system/34_recommendation_comparison.ipynb)
- [`46_recommendation_engine_v4.ipynb`](09_recommendation_system/46_recommendation_engine_v4.ipynb)
- [`47_recommendation_comparison.ipynb`](09_recommendation_system/47_recommendation_comparison.ipynb)
- [`59_hybrid_ai_recommendation.ipynb`](09_recommendation_system/59_hybrid_ai_recommendation.ipynb)
- [`69_personalized_recommendation.ipynb`](09_recommendation_system/69_personalized_recommendation.ipynb)
- [`77_recommendation_weight_sensitivity.ipynb`](09_recommendation_system/77_recommendation_weight_sensitivity.ipynb)
- [`78_feedback_analysis.ipynb`](09_recommendation_system/78_feedback_analysis.ipynb)
- [`79_personalization_evaluation.ipynb`](09_recommendation_system/79_personalization_evaluation.ipynb)
- [`89_recommendation_optimization.ipynb`](09_recommendation_system/89_recommendation_optimization.ipynb)
- [`96_recommendation_bug_analysis.ipynb`](09_recommendation_system/96_recommendation_bug_analysis.ipynb)
- [`97_multifactor_scoring.ipynb`](09_recommendation_system/97_multifactor_scoring.ipynb)
- [`106_business_plan_architecture.ipynb`](09_recommendation_system/106_business_plan_architecture.ipynb)
- [`109_business_model_canvas.ipynb`](09_recommendation_system/109_business_model_canvas.ipynb)
- [`110_swot_analysis.ipynb`](09_recommendation_system/110_swot_analysis.ipynb)
- [`111_marketing_strategy.ipynb`](09_recommendation_system/111_marketing_strategy.ipynb)
- [`116_business_roadmap.ipynb`](09_recommendation_system/116_business_roadmap.ipynb)
- [`119_business_plan_evaluation.ipynb`](09_recommendation_system/119_business_plan_evaluation.ipynb)
- [`126_business_plan_quality.ipynb`](09_recommendation_system/126_business_plan_quality.ipynb)
- [`127_recommendation_coverage.ipynb`](09_recommendation_system/127_recommendation_coverage.ipynb)
- [`135_recommendation_quality.ipynb`](09_recommendation_system/135_recommendation_quality.ipynb)
- [`148_recommendation_personalization.ipynb`](09_recommendation_system/148_recommendation_personalization.ipynb)

### `10_llm_and_rag/` (33 notebooks)
- [`51_multilingual_embeddings.ipynb`](10_llm_and_rag/51_multilingual_embeddings.ipynb)
- [`52_vector_database_indexing.ipynb`](10_llm_and_rag/52_vector_database_indexing.ipynb)
- [`53_hybrid_information_retrieval.ipynb`](10_llm_and_rag/53_hybrid_information_retrieval.ipynb)
- [`54_khmer_language_processing.ipynb`](10_llm_and_rag/54_khmer_language_processing.ipynb)
- [`55_intent_classification.ipynb`](10_llm_and_rag/55_intent_classification.ipynb)
- [`56_llm_integration.ipynb`](10_llm_and_rag/56_llm_integration.ipynb)
- [`57_rag_pipeline.ipynb`](10_llm_and_rag/57_rag_pipeline.ipynb)
- [`58_ai_tool_calling.ipynb`](10_llm_and_rag/58_ai_tool_calling.ipynb)
- [`60_grounded_response_generation.ipynb`](10_llm_and_rag/60_grounded_response_generation.ipynb)
- [`61_hallucination_evaluation.ipynb`](10_llm_and_rag/61_hallucination_evaluation.ipynb)
- [`62_retrieval_evaluation.ipynb`](10_llm_and_rag/62_retrieval_evaluation.ipynb)
- [`63_llm_performance_comparison.ipynb`](10_llm_and_rag/63_llm_performance_comparison.ipynb)
- [`64_hybrid_ai_evaluation.ipynb`](10_llm_and_rag/64_hybrid_ai_evaluation.ipynb)
- [`68_adaptive_conversation.ipynb`](10_llm_and_rag/68_adaptive_conversation.ipynb)
- [`76_khmer_llm_comparison.ipynb`](10_llm_and_rag/76_khmer_llm_comparison.ipynb)
- [`90_khmer_llm_benchmark.ipynb`](10_llm_and_rag/90_khmer_llm_benchmark.ipynb)
- [`91_advanced_rag_evaluation.ipynb`](10_llm_and_rag/91_advanced_rag_evaluation.ipynb)
- [`102_khmer_conversation_evaluation.ipynb`](10_llm_and_rag/102_khmer_conversation_evaluation.ipynb)
- [`103_rag_quality_analysis.ipynb`](10_llm_and_rag/103_rag_quality_analysis.ipynb)
- [`117_grounded_business_plan_generation.ipynb`](10_llm_and_rag/117_grounded_business_plan_generation.ipynb)
- [`123_llm_generation_verification.ipynb`](10_llm_and_rag/123_llm_generation_verification.ipynb)
- [`125_khmer_business_language.ipynb`](10_llm_and_rag/125_khmer_business_language.ipynb)
- [`134_khmer_nlu_evaluation.ipynb`](10_llm_and_rag/134_khmer_nlu_evaluation.ipynb)
- [`137_rag_grounding_evaluation.ipynb`](10_llm_and_rag/137_rag_grounding_evaluation.ipynb)
- [`138_conversation_memory_evaluation.ipynb`](10_llm_and_rag/138_conversation_memory_evaluation.ipynb)
- [`142_local_llm_reliability.ipynb`](10_llm_and_rag/142_local_llm_reliability.ipynb)
- [`143_advanced_khmer_nlu.ipynb`](10_llm_and_rag/143_advanced_khmer_nlu.ipynb)
- [`144_conversation_intelligence.ipynb`](10_llm_and_rag/144_conversation_intelligence.ipynb)
- [`149_hybrid_rag_optimization.ipynb`](10_llm_and_rag/149_hybrid_rag_optimization.ipynb)
- [`150_ai_grounding_validation.ipynb`](10_llm_and_rag/150_ai_grounding_validation.ipynb)
- [`165_khmer_nlu_and_entity_extraction.ipynb`](10_llm_and_rag/165_khmer_nlu_and_entity_extraction.ipynb)
- [`166_hybrid_rag_retrieval_evaluation.ipynb`](10_llm_and_rag/166_hybrid_rag_retrieval_evaluation.ipynb)
- [`168_conversation_memory_reliability.ipynb`](10_llm_and_rag/168_conversation_memory_reliability.ipynb)

### `11_system_evaluation/` (19 notebooks)
- [`24_system_performance.ipynb`](11_system_evaluation/24_system_performance.ipynb)
- [`49_v5_environment_audit.ipynb`](11_system_evaluation/49_v5_environment_audit.ipynb)
- [`66_v6_system_audit.ipynb`](11_system_evaluation/66_v6_system_audit.ipynb)
- [`94_v6_5_system_performance.ipynb`](11_system_evaluation/94_v6_5_system_performance.ipynb)
- [`104_v6_6_engine_comparison.ipynb`](11_system_evaluation/104_v6_6_engine_comparison.ipynb)
- [`118_document_export_validation.ipynb`](11_system_evaluation/118_document_export_validation.ipynb)
- [`124_ai_performance_optimization.ipynb`](11_system_evaluation/124_ai_performance_optimization.ipynb)
- [`128_document_export_quality.ipynb`](11_system_evaluation/128_document_export_quality.ipynb)
- [`129_api_integration_readiness.ipynb`](11_system_evaluation/129_api_integration_readiness.ipynb)
- [`131_system_bug_audit.ipynb`](11_system_evaluation/131_system_bug_audit.ipynb)
- [`139_performance_benchmark.ipynb`](11_system_evaluation/139_performance_benchmark.ipynb)
- [`141_v73_existing_system_audit.ipynb`](11_system_evaluation/141_v73_existing_system_audit.ipynb)
- [`152_ai_performance_benchmark.ipynb`](11_system_evaluation/152_ai_performance_benchmark.ipynb)
- [`153_concurrent_session_evaluation.ipynb`](11_system_evaluation/153_concurrent_session_evaluation.ipynb)
- [`154_end_to_end_quality_evaluation.ipynb`](11_system_evaluation/154_end_to_end_quality_evaluation.ipynb)
- [`161_recommendation_evaluation.ipynb`](11_system_evaluation/161_recommendation_evaluation.ipynb)
- [`164_personalization_and_holdout_evaluation.ipynb`](11_system_evaluation/164_personalization_and_holdout_evaluation.ipynb)
- [`167_conversational_ai_quality_evaluation.ipynb`](11_system_evaluation/167_conversational_ai_quality_evaluation.ipynb)
- [`169_corrected_rag_and_llm_evaluation.ipynb`](11_system_evaluation/169_corrected_rag_and_llm_evaluation.ipynb)

### `12_thesis_results/` (12 notebooks)
- [`36_final_research_results.ipynb`](12_thesis_results/36_final_research_results.ipynb)
- [`48_v4_research_results.ipynb`](12_thesis_results/48_v4_research_results.ipynb)
- [`65_v5_final_research_results.ipynb`](12_thesis_results/65_v5_final_research_results.ipynb)
- [`80_v6_final_research_results.ipynb`](12_thesis_results/80_v6_final_research_results.ipynb)
- [`93_human_evaluation_preparation.ipynb`](12_thesis_results/93_human_evaluation_preparation.ipynb)
- [`95_v6_5_final_research_results.ipynb`](12_thesis_results/95_v6_5_final_research_results.ipynb)
- [`105_v6_6_final_research_results.ipynb`](12_thesis_results/105_v6_6_final_research_results.ipynb)
- [`120_v7_final_research_results.ipynb`](12_thesis_results/120_v7_final_research_results.ipynb)
- [`130_v7_1_final_research_results.ipynb`](12_thesis_results/130_v7_1_final_research_results.ipynb)
- [`140_v7_2_final_results.ipynb`](12_thesis_results/140_v7_2_final_results.ipynb)
- [`155_v73_final_research_results.ipynb`](12_thesis_results/155_v73_final_research_results.ipynb)
- [`159_final_ml_research_findings.ipynb`](12_thesis_results/159_final_ml_research_findings.ipynb)
