# Preparation and leakage controls

Read raw Stata values with categorical conversion off. Preserve value labels separately. The target requires n7 in 1, 2, 3. Keep 1,515 interviews, including the 55 records with unknown experience that the original procedure excluded. This targets a different population from the legacy 1,460. The exclusions may depend on profit or location.

Mask negative responses only in the selected nonnegative feature domains. Missing categories form their own levels. Unseen levels produce zero indicator vectors. Impute quantitative predictors using the training median, add missingness flags where learned and standardize within each fit. No oversampling. Never join outcomes to POI categories or use duplicate summaries as independent observations.

The versioned analytic table is a cleaned pre-split export. The training pipeline consumes raw inputs and recreates it. Fold predictions reference zero-based row positions. The launch proxy file is a research ablation and never accepted as a trained model input online. Inference uses validated profile fields. Survey imports remain pending review.