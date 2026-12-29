"""Exploratory retrieval. Nearest text is not an identity decision."""

import joblib
import pandas as pd
from sklearn.base import clone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import LeaveOneGroupOut

from src.directory import OUT, ROOT, connect

dest = ROOT / "models/v4"
with connect() as c:
    docs = pd.read_sql_query(
        """select id,group_concat(distinct description) text from activities group by id order by id""",
        c,
    )
vectorizer = TfidfVectorizer(
    analyzer="char", ngram_range=(3, 5), min_df=3, sublinear_tf=True
)
matrix = vectorizer.fit_transform(docs.text)
joblib.dump(vectorizer, dest / "activity-retrieval-4.0.joblib", compress=3)
results = []
for i in range(0, len(docs), 500):
    scores = (matrix @ matrix[i].T).toarray().ravel()
    scores[i] = -1
    for j in scores.argsort()[-3:][::-1]:
        results.append((docs.id[i], docs.id[j], scores[j]))
pd.DataFrame(results, columns=["query", "related", "cosine"]).to_csv(
    OUT / "retrieval_sample.csv", index=False
)
d = pd.read_csv(ROOT / "datasets/v2/analytic.csv")
y = d.pop("target")
metrics = []
for key in ("logit", "forest", "boost", "no_city"):
    model = clone(joblib.load(dest / (key + "-4.0.joblib")))
    x = d if key != "no_city" else d.drop(columns="city")
    for a, b in LeaveOneGroupOut().split(x, y, d.city):
        pred = model.fit(x.iloc[a], y.iloc[a]).predict_proba(x.iloc[b])[:, 1]
        metrics.append(
            dict(
                model=key,
                city=d.city.iloc[b[0]],
                train_rate=y.iloc[a].mean(),
                test_rate=y.iloc[b].mean(),
                predicted=pred.mean(),
                auc=roc_auc_score(y.iloc[b], pred) if y.iloc[b].nunique() > 1 else None,
            )
        )
pd.DataFrame(metrics).round(4).to_csv(OUT / "city_shift.csv", index=False)
