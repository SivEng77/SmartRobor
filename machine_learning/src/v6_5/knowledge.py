import time
from functools import lru_cache
from typing import Literal

import numpy as np
from pydantic import Field

from src.financial_engine import Strict
from src.v5.knowledge import clean, embed, snapshot, tokens
from src.v6_5.data import DATA, OUT, normalize


class Search(Strict):
    query: str = Field(min_length=1, max_length=500)
    mode: Literal["keyword", "bm25", "vector", "hybrid", "reranked"] = "reranked"
    province: str | None = None
    category: str | None = None
    source_type: str | None = None
    company_name: str | None = Field(None, max_length=140)
    k: int = Field(5, ge=1, le=15)


@lru_cache(256)
def vector(q):
    return np.array(embed([q], "query: ")[0])


@lru_cache(1)
def matrix():
    return np.load(DATA / "vectors.npy", allow_pickle=False)


def search(q):
    if q.company_name:
        from api.v4 import Filters
        from api.v4 import search as directory

        r = directory(
            Filters(
                q=q.company_name,
                province=q.province,
                category=q.category,
                page_size=q.k,
                source="MoC",
            )
        )
        return {
            "items": [
                dict(
                    id=x["id"],
                    text=x.get("name_en") or x.get("name_km"),
                    source="MoC",
                    precision=x.get("location_precision"),
                )
                for x in r["items"]
            ],
            "total": r["total"],
            "provider": "SQL",
        }
    docs, bm = snapshot()
    query = normalize(clean(q.query))
    if not query:
        raise ValueError("Empty query")
    for a, b in {
        "កាហ្វេ": "coffee cafe",
        "coffee shop": "cafe",
        "mini mart": "convenience",
        "ប្រាក់បម្រុង": "emergency reserve",
        "ដើមទុន": "startup capital",
        "ចំណេញ": "profit",
        "ថ្លៃជួល": "rent",
        "អតិថិជន": "customer",
        "ប្រាក់ចំណូល": "revenue",
    }.items():
        if a in query:
            query += " " + b
    terms = set(tokens(query))
    scores = bm.get_scores(list(terms))
    semantic = None
    mode = q.mode
    if mode in ["vector", "hybrid", "reranked"]:
        try:
            semantic = matrix() @ vector(query)
        except (ImportError, ValueError, OSError, RuntimeError):
            if mode == "vector":
                raise ValueError("Vector unavailable")
            mode = "bm25"
    pool = []
    for i, r in enumerate(docs):
        if any(
            getattr(q, k) and getattr(q, k) != r.get(k)
            for k in ["province", "category", "source_type"]
        ):
            continue
        if r.get("source_type") in ["company", "business"] or str(
            r["record_id"]
        ).startswith("M1000"):
            continue
        overlap = len(terms.intersection(tokens(r["text"]))) / max(1, len(terms))
        similarity = float(semantic[i]) if semantic is not None else 0
        score = dict(
            keyword=overlap,
            bm25=float(scores[i]),
            vector=similarity,
            hybrid=similarity + float(scores[i]) / (10 + abs(scores[i])),
            reranked=similarity + float(scores[i]) / (10 + abs(scores[i])) + overlap,
        )[mode]
        if mode == "vector" and similarity < 0.81 or mode != "vector" and not overlap:
            continue
        if score > 0:
            pool.append(dict(r, score=round(score, 5)))
    selected = []
    seen = set()
    for r in sorted(pool, key=lambda r: -r["score"]):
        if r["document_id"] not in seen:
            selected.append(r)
            seen.add(r["document_id"])
        if len(selected) == q.k:
            break
    return dict(items=selected, provider=mode, requested=q.mode)


if __name__ == "__main__":
    import pandas as pd

    docs, _ = snapshot()
    print(
        len(docs),
        pd.Series([x["source_type"] for x in docs]).value_counts(),
        flush=True,
    )
    vectors = np.array(embed([r["text"] for r in docs], "passage: "), dtype="float32")
    assert vectors.shape == (len(docs), 384) and np.isfinite(vectors).all()
    np.save(DATA / "vectors.npy", vectors)
    results = []
    for query in [
        "coffee shop",
        "business startup capital",
        "ប្រាក់បម្រុង",
        "ដើមទុន",
        "rent and working capital",
        "ការគណនាប្រាក់ចំណេញ",
        "supplier verification",
        "break even revenue",
    ]:
        for mode in ["keyword", "bm25", "vector", "hybrid", "reranked"]:
            vector.cache_clear()
            start = time.perf_counter()
            r = search(Search(query=query, mode=mode))
            results.append(
                dict(
                    query=query,
                    mode=mode,
                    actual=r["provider"],
                    ms=(time.perf_counter() - start) * 1000,
                    returned=len(r["items"]),
                    ids="|".join(x["id"] for x in r["items"]),
                )
            )
    pd.DataFrame(results).to_csv(OUT / "retrieval_evaluation.csv", index=False)
