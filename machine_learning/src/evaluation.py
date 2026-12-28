"""Use only on independent, complete judgments for each query's catalog."""

import math

import numpy as np
from sklearn.metrics import cohen_kappa_score


def ranking_metrics(ranked: list[str], judgments: dict[str, int], k: int) -> dict:
    if (
        k < 1
        or not judgments
        or set(ranked) - judgments.keys()
        or len(set(ranked)) != len(ranked)
        or any(v not in (0, 1) for v in judgments.values())
    ):
        raise ValueError("Need unique candidates and binary judgments")
    hits = [judgments[c] for c in ranked[:k]]
    positives = sum(judgments.values())
    ideal = sum(1 / math.log2(i + 2) for i in range(min(k, positives)))
    return dict(
        precision=sum(hits) / k,
        recall=sum(hits) / positives if positives else None,
        hit=int(any(hits)),
        ndcg=sum(v / math.log2(i + 2) for i, v in enumerate(hits)) / ideal
        if ideal
        else None,
    )


def feedback_metrics(lists, catalog, groups, expert_a, expert_b, ratings):
    if (
        not lists
        or not catalog
        or not ratings
        or any(v not in range(1, 6) for v in ratings)
    ):
        raise ValueError("Missing feedback or invalid rating")
    pairs = [
        groups[a] != groups[b]
        for row in lists
        for i, a in enumerate(row)
        for b in row[:i]
    ]
    return dict(
        coverage=len(set().union(*lists)) / len(catalog),
        diversity=float(np.mean(pairs)) if pairs else None,
        kappa=float(cohen_kappa_score(expert_a, expert_b))
        if len(set(expert_a) | set(expert_b)) > 1
        else None,
        satisfaction=float(np.mean(ratings)),
    )
