# Retrospective classification protocol

Use scripts.v6_5_financial_analysis.train_models on datasets/v2/analytic.csv. The n7 target distinguishes reported profit from loss or break-even. Exclude 244 unknowns. The remaining 1,515 labels describe existing businesses. Compare activity, b10, age and b1 with and without city. Keep imputation, scaling and categorical encoding inside fitted pipelines.

Reserve 303 stratified examples with seed 65 for the prior and tuned logistic model. Use five development folds for algorithm comparison, nested tuning and sigmoid calibration for the tuned model. Separate two-fold group and leave-one-city-out diagnostics use all labels. They overlap the random split and cannot serve as additional independent tests. Consult model_comparison.csv, calibration.csv, feature_importance.csv and shap_tree.csv. Associations do not identify causal effects.

[Release report and replication evidence](../../reports/v6_5/implementation_report.md)
