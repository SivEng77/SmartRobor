# Classification experiments

Compare prior-only Dummy, logistic regression, a depth-limited tree, Random Forest, Extra Trees, Gradient Boosting, histogram boosting and XGBoost. The first two provide interpretable controls. Tree ensembles test interactions, with depth or leaf constraints to limit variance. CPU seed 42 is shared by stochastic estimators. Optional CatBoost, LightGBM and SHAP were absent. The small logistic search does not require Optuna.

| D model | Random ROC-AUC | Held-out city ROC-AUC |
|---|---:|---:|
| Dummy | .5000 | .5000 |
| Logistic | .8837 | .5091 |
| Decision tree | .8861 | .5470 |
| Random forest | .9172 | .4552 |
| Extra trees | .9075 | .4850 |
| Gradient boosting | .9092 | .5005 |
| Histogram boosting | .9172 | .5308 |
| XGBoost | .9190 | .5296 |

Nested logistic tuning compares four regularization strengths with and without balanced weighting. Random search tests four of the eight combinations. For geographic assessment, each outer fit uses a three-way GroupKFold internally. Sigmoid calibration also uses inner training folds. City AUC was .5003 for grid, .4984 for random search and .4373 for calibration. No candidate warrants deployment. See ../reports/v2/tuning.csv and comparison.csv.