"""Behavior checks independent of generation and the original generated suite."""

import json
from pathlib import Path
import pytest
from api.v4 import provinces
from src.v5 import knowledge as kb
from src.v5.intent import extract
from src.v5.service import chat, Chat

qs = json.loads(Path("reports/v5_1/questions.json").read_bytes())


def ask(i, ctx=None):
    return chat(
        Chat(
            message=qs[i] if isinstance(i, int) else i,
            language="auto",
            context=ctx or {},
            use_rag=False,
            use_llm=False,
        )
    )


@pytest.mark.parametrize("p", provinces())
def test_province_only(p):
    for text in [p["km"], p["province"]]:
        a = extract("Recommend 3 businesses in " + text + " $5,000")
        assert (a["province"], a["district"], a["commune"]) == (
            p["province"],
            None,
            None,
        )
        assert a["investment_budget"] == 5000


def test_battambang():
    a = ask(0)
    b = ask(
        0,
        dict(
            intent="search_moc_companies",
            province="Phnom Penh",
            q="ZZZ",
            district="Sen Sok",
            group="Construction",
            top_n=10,
            language="en",
        ),
    )
    for r in [a, b]:
        c = r["context"]
        assert c["primary_intent"] == "recommend_business" and c[
            "secondary_intents"
        ] == ["assess_business_risk"]
        assert c["language"] == "km" and c["recommendation_count"] == 3 and "q" not in c
        assert r["tools"] == ["recommend_business"] and "items" not in r["data"]
        assert len(r["data"]["recommendations"]) == 3
        for row in r["data"]["recommendations"]:
            f = row["financial"]
            assert f["total_required"] + f["remaining_available_budget"] == 5000
            assert row["registry"]["mapped_in_radius"] is None and row["risk_factors"]
            assert row["basis"] == "SIMULATED"
    assert a["data"] == b["data"]


def test_followups():
    a = ask(0)
    b = ask(9, a["context"])
    c = ask(10, b["context"])
    assert b["context"]["investment_budget"] == 10000
    assert c["context"]["province"] == "Battambang" and c["context"]["language"] == "km"
    assert [r["category"] for r in b["data"]["recommendations"]] == [
        r["category"] for r in c["data"]["recommendations"]
    ]
    assert ask(5)["context"]["categories_to_compare"] == ["cafe", "restaurant"]
    assert ask(4)["context"]["group"] == "Construction"
    assert "province" in ask(3)["missing"]
    assert ask(2)["context"]["province"] == "Siem Reap"
    assert ask(6)["context"]["language"] == "en"
    assert ask(8)["missing"] == ["finance"]


def test_composite():
    c = extract(
        "Recommend a cafe with financial analysis, risk, market analysis and competition in SiemReap"
    )
    assert c["province"] == "Siem Reap"
    assert set(c["secondary_intents"]) == {
        "analyze_competition",
        "assess_business_risk",
        "analyze_financial_feasibility",
        "analyze_location",
    }
    assert extract("ចង់បើកហាងកាហ្វែ in Battambong")["category"] == "cafe"


def test_too_small_and_zero_results():
    a = ask("Recommend three businesses in Kampot with $1")
    assert a["data"]["recommendations"] == [] and not a["citations"]
    assert not ask("Find companies named zzyy0123579")["data"]["items"]
    assert "No matching records" in ask("Find companies named zzyy0123579")["answer"]


def test_filter_and_dedup():
    hits = kb.retrieve(
        kb.Query(
            q="Economic census 2022 establishments",
            mode="keyword",
            province="Battambang",
        )
    )
    assert hits and all(r["province"] == "Battambang" for r in hits)
    assert len({r["document_id"] for r in hits}) == len(hits)
    hits = kb.retrieve(kb.Query(q="coffee shop", mode="keyword", category="cafe"))
    assert hits and all(r["category"] == "cafe" for r in hits)
    assert not kb.retrieve(kb.Query(q="unknownzz001", mode="keyword"))


def test_prior_routing():
    for q in json.loads(Path("datasets/v5/questions.json").read_bytes()):
        assert extract(q["message"], q.get("context"))["intent"] == q["target"], q["id"]
