"""Compare category composition in occupied 1 km UTM cells."""

import os

os.environ["OMP_NUM_THREADS"] = "2"
from sklearn.cluster import DBSCAN, HDBSCAN, AgglomerativeClustering, KMeans
from sklearn.metrics import (
    adjusted_rand_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)

import numpy as np
import pandas as pd
from src.geographic_engine import points, project
from src.recommendation_engine import business_data

d = points[points.category.isin(business_data.category)].copy()
x, y = project.transform(d.longitude.to_numpy(), d.latitude.to_numpy())
d["east"] = (x // 1000).astype(int)
d["north"] = (y // 1000).astype(int)
cells = pd.crosstab([d.east, d.north], d.category)
cells = cells[cells.sum(axis=1) >= 10]
X = np.sqrt(cells.div(cells.sum(axis=1), axis=0)).to_numpy()
rng = np.random.default_rng(42)
rows = []
for name, m in [
    (f"KMeans{k}", KMeans(k, n_init=20, random_state=42)) for k in range(2, 7)
] + [
    ("Agglomerative", AgglomerativeClustering(2)),
    ("DBSCAN", DBSCAN(eps=0.35, min_samples=5)),
    ("HDBSCAN", HDBSCAN(min_cluster_size=8)),
]:
    labels = m.fit_predict(X)
    keep = labels >= 0
    k = len(set(labels[keep]))
    stability = []
    for _ in range(20):
        i = rng.choice(len(X), int(0.85 * len(X)), replace=False)
        stability.append(adjusted_rand_score(labels[i], m.fit_predict(X[i])))
    scores = (
        [
            s(X[keep], labels[keep])
            for s in [silhouette_score, davies_bouldin_score, calinski_harabasz_score]
        ]
        if 1 < k < keep.sum()
        else [None] * 3
    )
    rows.append([name, k, keep.mean(), np.mean(stability), *scores])
    if name == "KMeans2":
        cells.assign(cluster=labels).to_csv("datasets/v2/grid.csv")
        cells.groupby(labels).mean().to_csv("reports/v2/profiles.csv")
pd.DataFrame(
    rows, columns="method k retained stability silhouette DB CH".split()
).to_csv("reports/v2/clusters.csv", index=False)
