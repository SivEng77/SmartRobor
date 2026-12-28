# Experimental / Research-Only Models

- **MoC Activity Sector Classifier** (`src/v7_2/ml_audit.py` — RandomForest 5-Fold GroupKFold `92.20%` Acc / `0.9189` Weighted-F1; LightGBM `91.08%`). Valid ML task evaluated offline; live classification keeps 265 uncertain codes pending human review.
- **Spatial Business Clustering** (`models/v2/` — K-Means on 163 OSM UTM cells). Research-only descriptive clustering.
