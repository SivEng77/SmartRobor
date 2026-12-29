"""Regression tests for SmartRobor AI V7.3.1 stability, portability, resource safety & NLU fixes."""

from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from api.main import app
from src.core.paths import ensure_project_root_on_path, resolve_project_root
from src.v6.memory import SQLite
from src.v6_6.rag import EvidenceSearchRequestV66
from src.v7_3 import VERSION
from src.v7_3.data_intelligence import get_data_lineage
from src.v7_3.khmer_nlu import extract_v73_intent
from src.v7_3.rag_v73 import _scrub_dev_paths, search_evidence_v73
from src.v7_3.self_check import check_response_grounding


def test_v731_version_single_source_of_truth():
    root = resolve_project_root()
    cfg = json.loads((root / "config/v73.json").read_text(encoding="utf-8"))
    assert VERSION == "7.3.1"
    assert app.version in (VERSION, "7.5.0", "7.5.1", "7.6.0", "7.6.1", "7.6.2", "7.7.0", "7.7.1", "7.7.2")
    assert cfg["version"] == VERSION
    assert get_data_lineage()["version"] == VERSION
    with TestClient(app) as client:
        r = client.get("/api/v7_3/diagnostics")
        assert r.status_code == 200
        assert r.json()["version"] == VERSION


def test_v731_project_root_resolver_and_155_notebooks_portable():
    root = resolve_project_root()
    assert (root / "api/main.py").exists()
    assert (root / "src").is_dir()
    assert resolve_project_root(root / "notebooks/01_data_collection") == root
    assert resolve_project_root(root / "notebooks/12_thesis_results") == root
    assert ensure_project_root_on_path(root / "notebooks/08_financial_analysis") == root

    nbs = sorted((root / "notebooks").rglob("*.ipynb"))
    assert len(nbs) >= 155
    abs_re = re.compile(r"[A-Za-z]:[/\\]{1,2}AI-Research", re.I)
    brittle_re = re.compile(r"""name\s*==\s*['"]notebooks['"]""")
    for nb_path in nbs:
        nb = json.loads(nb_path.read_text(encoding="utf-8"))
        for cell in nb.get("cells", []):
            if cell.get("cell_type") != "code":
                continue
            code = "".join(cell.get("source", []))
            assert not abs_re.search(code), f"Hardcoded absolute path in {nb_path}"
            assert not brittle_re.search(code), f"Brittle 1-level notebooks check in {nb_path}"


def test_v731_sqlite_memory_closes_handles_cleanly(tmp_path: Path):
    db_file = tmp_path / "mem_v731.sqlite"
    repo = SQLite(str(db_file))
    for i in range(25):
        repo.save(f"owner-{i}", {"budget": 1000 + i})
        loaded = repo.load(f"owner-{i}")
        assert loaded == {"budget": 1000 + i}
    # Deleting the temporary SQLite file immediately succeeds on Windows only if all handles were closed
    db_file.unlink()
    assert not db_file.exists()


def test_v731_rag_path_scrubbing_and_deduplication():
    dirty = r"Loaded from D:\AI-Research\datasets/v4/directory.sqlite and src/v7_3/rag.py"
    cleaned = _scrub_dev_paths(dirty)
    assert "AI-Research" not in cleaned
    assert "directory.sqlite" not in cleaned
    assert "datasets/v4" not in cleaned
    assert "src/v7_3" not in cleaned

    res = search_evidence_v73(EvidenceSearchRequestV66(query="Battambang coffee shop economic census", mode="reranked", k=5))
    texts = [x["text"] for x in res["items"]]
    assert len(texts) == len(set(texts))
    for item in res["items"]:
        assert "AI-Research" not in (item.get("text") or "")
        assert ".sqlite" not in (item.get("limitation") or "")

    # Self-check rejects drive-agnostic repo paths too
    chk = check_response_grounding(
        text=r"See C:\AI-Research\datasets/v4/directory.sqlite for details.",
        language="en",
        allowed_numbers=set(),
    )
    assert not chk["passed"]
    assert "developer_file_path_leaked" in chk["failure_reasons"]


def test_v731_directory_search_chat_routing_and_no_gps_fabrication():
    nlu_en = extract_v73_intent("Find registered businesses related to coffee.")
    assert nlu_en["primary_intent"] == "directory_search"
    assert nlu_en["directory_query"] == "coffee"

    nlu_mix = extract_v73_intent("សូមស្វែងរក MoC registered coffee shops នៅ Phnom Penh")
    assert nlu_mix["primary_intent"] == "directory_search"
    assert nlu_mix["delta"].get("province") == "Phnom Penh"

    with TestClient(app) as client:
        r = client.post(
            "/api/v7_3/chat",
            json={"message": "Find registered businesses related to coffee.", "use_llm": False},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["primary_intent"] == "directory_search"
        assert body["directory_results"]["total"] > 0
        assert body["directory_results"]["gps_fabricated"] is False
        assert all(it["has_gps"] is False for it in body["directory_results"]["items"])


def test_v731_mixed_rent_pct_payback_what_if_and_ai_explain():
    nlu_sales = extract_v73_intent("What happens if sales decrease by 20%?")
    assert nlu_sales["what_if"] == {"kind": "sales_decrease_pct", "pct": 20.0}

    nlu_rent_usd = extract_v73_intent("បើថ្លៃជួលឡើង ៣០០ ដុល្លារវិញ?")
    assert nlu_rent_usd["what_if"] == {"kind": "rent_increase_usd", "amount": 300.0}

    nlu_rent = extract_v73_intent("បើ rent ឡើង 20% តើប៉ះពាល់យ៉ាងណា?")
    assert nlu_rent["primary_intent"] == "financial_what_if"
    assert nlu_rent["what_if"] == {"kind": "rent_increase_pct", "pct": 20.0}

    nlu_pb = extract_v73_intent("តើខ្ញុំអាចរួចដើមក្នុងរយៈពេលប៉ុន្មានខែ?")
    assert nlu_pb["primary_intent"] == "financial_what_if"
    assert nlu_pb["what_if"] == {"kind": "payback_period"}

    nlu_exp = extract_v73_intent("ហេតុអ្វីបានជា AI ណែនាំអាជីវកម្មនេះ?")
    assert nlu_exp["primary_intent"] == "explain_recommendation"

    with TestClient(app) as client:
        r1 = client.post("/api/v7_3/chat", json={"message": "បើ rent ឡើង 20% តើប៉ះពាល់យ៉ាងណា?", "use_llm": False})
        assert r1.status_code == 200
        assert r1.json()["primary_intent"] == "financial_what_if"
        assert "what_if_calculation" in r1.json()

        r2 = client.post("/api/v7_3/chat", json={"message": "តើខ្ញុំអាចរួចដើមក្នុងរយៈពេលប៉ុន្មានខែ?", "use_llm": False})
        assert r2.status_code == 200
        assert r2.json()["primary_intent"] == "financial_what_if"
        assert r2.json()["what_if_calculation"]["kind"] == "payback_period"


def test_v731_profitability_prediction_stays_disabled():
    with TestClient(app) as client:
        r = client.get("/api/v7_3/diagnostics")
        assert r.status_code == 200
        assert r.json()["profitability_prediction_enabled"] is False
        r2 = client.post("/api/v7_3/chat", json={"message": "Can you guarantee 100% profit?", "use_llm": False})
        assert r2.status_code == 200
        assert r2.json()["profitability_prediction_enabled"] is False
