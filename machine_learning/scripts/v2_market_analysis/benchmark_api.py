"""Run in a fresh interpreter to measure local ASGI performance."""

import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
import psutil
from fastapi.testclient import TestClient

from scripts.shared.api_examples import profile, requests

clock = time.perf_counter()
for path in [
    "business_market_analysis_simulated",
    "poi_clean",
    "economic_census_clean",
]:
    pd.read_csv("datasets/processed/" + path + ".csv")
csv_ms = (time.perf_counter() - clock) * 1000
start = time.perf_counter()
from api.main import app
from src.recommendation_engine_v2 import Profile, recommend, score, weights

load_ms = (time.perf_counter() - start) * 1000
r = Path("reports/v2")
items = []
headers = (
    {"Authorization": "Bearer " + os.environ["SMARTROBOR_TOKEN"]}
    if os.getenv("SMARTROBOR_TOKEN")
    else {}
)
with TestClient(app, headers=headers) as client:
    for path in ["health", "model-info", "categories", "provinces", *requests]:
        url = "/api/v2/" + path
        payload = requests.get(path)
        response = (
            client.get(url) if payload is None else client.post(url, json=payload)
        )
        response.raise_for_status()
        item = dict(
            method="GET" if payload is None else "POST",
            url="{{baseUrl}}" + url,
            header=[dict(key="Content-Type", value="application/json")],
        )
        if payload is not None:
            item["body"] = dict(mode="raw", raw=json.dumps(payload, indent=2))
        items.append(dict(name=path, request=item))
        if path == "recommend":
            Path("docs/example_response.json").write_text(
                json.dumps(response.json(), ensure_ascii=False, indent=2),
                encoding="utf8",
            )
    samples = []
    for i in range(200):
        t = time.perf_counter()
        res = client.post("/api/v2/recommend", json=profile)
        res.raise_for_status()
        samples.append((time.perf_counter() - t) * 1000)
pd.Series(samples, name="ms").to_csv(r / "latency.csv", index=False)
stats = dict(
    csv_read_ms=csv_ms,
    n=len(samples),
    mean_ms=np.mean(samples),
    median_ms=np.median(samples),
    p95_ms=np.percentile(samples, 95),
    p99_ms=np.percentile(samples, 99),
    rss_mib=psutil.Process().memory_info().rss / 2**20,
    service_import_including_data_ms=load_ms,
    prediction_ms=None,
)
print(stats)
(r / "performance.json").write_text(json.dumps(stats, indent=2))
Path("docs/openapi.json").write_text(json.dumps(app.openapi(), indent=2))
Path("docs/SmartRobor.postman_collection.json").write_text(
    json.dumps(
        dict(
            info=dict(
                name="SmartRobor v2",
                schema="https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
            ),
            variable=[dict(key="baseUrl", value="http://127.0.0.1:8000")],
            item=items,
        ),
        indent=2,
    )
)
rows = []
for budget in [4000, 5000, 7500, 10000]:
    a = recommend(Profile(**(profile | dict(investment_budget=budget))))
    for pref in [0, 2, 5, 10, 15, 20, 25]:
        w = weights | dict(preference=pref, budget=30 - pref)
        for i, b in enumerate(
            sorted(
                a["recommendations"], key=lambda v: -score(v["score_breakdown"], w)[0]
            ),
            1,
        ):
            rows.append(
                [budget, pref, b["category"], score(b["score_breakdown"], w)[0], i]
            )
pd.DataFrame(
    rows, columns="budget preference category suitability rank".split()
).to_csv(r / "sensitivity.csv", index=False)
