# V4 research model cards

All results are exploratory. See [comparison](../reports/v4/model_comparison.csv), [city shift](../reports/v4/city_shift.csv) and the artifact inventory in models/v4. No joblib file is loaded by an API endpoint. Load trusted local artifacts only.

## A · Existing-firm profit

The labeled 2024 informal enterprise subset contains 1,515 observations across four cities. The target is the existing profit indicator. Inputs include city, activity, owner experience, firm age, owners, written records, digital receipts, hours and family workers. Missing numeric inputs receive training-fold medians and indicators. Categorical codes are one-hot encoded with unknowns ignored. The no_city ablation omits city. The prior baseline uses no predictors.

Five shuffled stratified folds test interpolation. Leave-one-city-out groups by city. The tuned logistic model selects regularization in three inner folds. The calibrated variant uses inner sigmoid calibration. Compare fixed logistic regression, depth-four tree, random forest, Extra Trees and XGBoost. All refit on the full dataset for analysis after evaluation. Metrics pool out-of-fold predictions, use threshold 0.5 and include average precision as the stepwise PR area. Confusion matrix order is TN, FP, FN, TP. Separate city AUCs are provided for four diagnostic models.

Random forest ROC-AUC fell from 0.9183 to 0.2372 pooled across held-out cities. For city 3, training prevalence was 80.15%, observed prevalence 8.76% and mean forest prediction 83.41%. City-specific intercepts, response patterns and operating features can encode location. Removing city from logistic regression changed the random score from 0.882 to 0.738 and the geographic score from 0.233 to 0.346. No launch cohort exists. See forest and tree impurity importance, logistic coefficients, city-level permutation AUC drops and tree.png. These are associations. No SHAP result was produced.

## B · Category assignment

No independent activity-to-category labels. Zero supervised examples. Do not use prefix mappings as test labels. Collect adjudicated multi-label examples and split related descriptions together before comparing character TF-IDF logistic regression to a human-reviewed baseline.

## C · Growth

The formal panel supplies positive permanent-worker counts and finance severity 0–4. Use log baseline headcount and finance severity. Predict any headcount increase, excluding missing follow-up, invalid values and training firms appearing in the later test cohort. Fit 96 firms from 2013–2016 and test 101 from 2016–2023. The prior, logistic and Extra Trees AUCs are 0.500, 0.632 and 0.529. All have balanced accuracy 0.5 and zero positive recall at 0.5. Unequal intervals and attrition prevent deployment. There is no validated comparable monetary regression target.

## D · Geographic profiles

Cluster 163 V2 grid cells by standardized log-one-plus counts for twelve business types. Easting, northing and prior clusters are excluded. Compare seeded K-Means with agglomerative clustering at three, five and seven groups. The best silhouette was 0.197 for three K-Means groups. Davies–Bouldin and Calinski–Harabasz results are in the comparison table. This describes mapped composition only. Apply log-one-plus before the stored scaler.

## E · Similarity

Fit character 3–5 gram TF-IDF on distinct activity text grouped by 30,858 MoC companies. Retrieve cosine neighbors for every 500th row. No relevance labels exist. Identical descriptions often tie. The API uses shared groups and province as transparent retrieval rules. The text experiment is offline only.

## F · Entity links

Zero independent matched-pair labels. See business_entity_resolution.md. Candidate priority is a heuristic. Estimate missed links before reporting recall.