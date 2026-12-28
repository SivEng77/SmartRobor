import json
from datetime import datetime, timezone
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse
from pydantic import Field

from src.v6.advisor import patch, respond, risks, suppliers
from src.v6.engine import (
    Profile,
    Scenario,
    Strict,
    census,
    discovery,
    rank,
    simulate,
    summary,
)
from src.v6.memory import session

router = APIRouter(prefix="/api/v6", tags=["SmartRobor V6"])
memory = Depends(session, scope="function")


class Chat(Strict):
    message: str = Field(
        min_length=1, max_length=2500, examples=["I have $5,000 in Battambang"]
    )
    language: Literal["en", "km"] | None = None


class Options(Strict):
    profile: Profile | None = None
    top_n: Literal[1, 2, 3, 5, 10] = 5
    business_ids: list[str] = Field(default_factory=list, max_length=10)


class Supplier(Strict):
    profile: Profile | None = None
    business_id: str = Field(min_length=1, max_length=60)
    keyword: str = Field("", max_length=80)
    page: int = Field(1, ge=1, le=10000)


class Feedback(Strict):
    business_id: str
    action: Literal[
        "like",
        "dislike",
        "save",
        "report",
        "unsuitable",
        "relevant",
        "alternatives",
        "rate",
    ]
    rating: int | None = Field(None, ge=1, le=5)
    reason: str = Field("", max_length=500)
    research_consent: bool = False


class Consent(Strict):
    remember: bool
    financial_consent: bool = False


class Risk(Strict):
    profile: Profile | None = None
    scenario: Scenario | None = None
    business_id: str | None = None


def current(state):
    return Profile(**state.get("profile", {}))


@router.get("/health")
def health():
    return dict(
        status="ready", engine="6.0", provider="rules", profitability_enabled=False
    )


@router.get("/models/status")
def models():
    try:
        data = httpx.get(
            "http://127.0.0.1:11434/api/tags", timeout=2, trust_env=False
        ).json()
        return dict(
            online=True,
            installed=[x["name"] for x in data["models"]],
            baseline="qwen3:4b",
        )
    except (httpx.HTTPError, ValueError, KeyError):
        return dict(online=False, provider="rules")


@router.get("/business-categories")
def categories(page: int = Query(1, ge=1), size: int = Query(50, ge=1, le=200)):
    data = discovery()
    return dict(
        total=len(data),
        items=data[(page - 1) * size : page * size],
        provinces=list(census()),
    )


@router.get("/profile")
def get_profile(state=memory):
    return summary(current(state)) | dict(
        remember=state.get("remember", False),
        financial_consent=state.get("financial_consent", False),
        saved=state.get("bookmarks", []),
    )


@router.put("/profile")
def put_profile(q: Profile, state=memory):
    p = patch(state.get("profile", {}), q.model_dump(exclude_unset=True))
    state["profile"] = p.model_dump(mode="json", exclude_none=True)
    state.pop("last", None)
    return get_profile(state)


@router.delete("/profile")
def clear(state=memory):
    state.clear()
    return {"cleared": True}


@router.put("/memory")
def consent(q: Consent, state=memory):
    state.update(
        remember=q.remember, financial_consent=q.remember and q.financial_consent
    )
    return get_profile(state)


@router.post("/profile/analyze")
@router.post("/profile/completeness")
def analyze(q: Profile):
    return summary(q)


@router.post("/chat")
def chat(q: Chat, state=memory):
    return respond(state, q.message, q.language)


@router.post("/chat/stream")
def stream(q: Chat, state=memory):
    data = chat(q, state)

    def events():
        for line in data["answer"].splitlines():
            yield "event: delta\ndata: " + json.dumps(line, ensure_ascii=False) + "\n\n"
        yield (
            "event: result\ndata: "
            + json.dumps(jsonable_encoder(data), ensure_ascii=False)
            + "\n\n"
        )

    return StreamingResponse(events(), media_type="text/event-stream")


def select(q, state, mode):
    p = q.profile or current(state)
    ids = q.business_ids
    if mode == "alternatives" and not ids:
        ids = [r["business_id"] for r in state.get("last", [])]
    if mode == "alternatives":
        p = p.model_copy(update={"excluded_categories": p.excluded_categories + ids})
    result = rank(p, 12 if ids and mode != "alternatives" else q.top_n)
    if ids and mode != "alternatives":
        result["recommendations"] = [
            r for r in result["recommendations"] if r["business_id"] in ids
        ]
    if mode == "compare" and not ids:
        result["recommendations"] = (
            state.get("last")
            if not q.profile and state.get("last")
            else result["recommendations"]
        )[:2]
    state["last"] = result["recommendations"]
    return result


@router.post("/recommend")
def recommend(q: Options, state=memory):
    return select(q, state, "rank")


@router.post("/recommend/explain")
def explain(q: Options, state=memory):
    return select(q, state, "explain")


@router.post("/compare")
def compare(q: Options, state=memory):
    return select(q, state, "compare")


@router.post("/recommend/alternatives")
def alternatives(q: Options, state=memory):
    return select(q, state, "alternatives")


@router.post("/financial/analyze")
@router.post("/financial/simulate")
@router.post("/financial/stress-test")
def finance(q: Scenario, state=memory):
    result = simulate(q)
    if "scenarios" in result:
        state["scenarios"] = (state.get("scenarios", []) + [q.model_dump(mode="json")])[
            -10:
        ]
    return result


@router.post("/risk/analyze")
def risk(q: Risk, state=memory):
    p = q.scenario.profile if q.scenario else q.profile or current(state)
    f = (
        simulate(q.scenario).get("scenarios", {}).get("base")
        if q.scenario
        else next(
            (
                r["financial"]
                for r in rank(p, 10)["recommendations"]
                if r["business_id"] == q.business_id
            ),
            None,
        )
    )
    return dict(risks=risks(p, f, q.business_id))


@router.post("/suppliers")
def supplier(q: Supplier, state=memory):
    return suppliers(q.profile or current(state), q.business_id, q.keyword, q.page)


@router.post("/feedback")
def feedback(q: Feedback, state=memory):
    r = next(
        (r for r in state.get("last", []) if r["business_id"] == q.business_id), None
    )
    if not r or q.action == "rate" and not q.rating:
        raise HTTPException(422, "Select a current result and supply a rating for rate")
    if q.action == "save" and q.business_id not in state.setdefault("bookmarks", []):
        state["bookmarks"].append(q.business_id)
    import uuid

    event = (
        q.model_dump()
        | {k: r[k] for k in ["rank", "score_breakdown", "category"]}
        | dict(
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine=r.get("engine", "6.0"),
            recommendation_id=r["recommendation_id"],
            event_id=uuid.uuid4().hex,
            owner_ref=state.setdefault("anonymous_ref", uuid.uuid4().hex),
        )
    )
    state["feedback"] = (state.get("feedback", []) + [event])[-200:]
    return event


@router.get("/feedback/export")
def export_labels(state=memory):
    """Owner-scoped preference labels for review. Excludes free text and unconsented events."""
    return {
        "labels": [
            {k: v for k, v in event.items() if k != "reason"}
            for event in state.get("feedback", [])
            if event.get("research_consent")
        ],
        "outcome": "preference only",
        "review_status": "unreviewed",
    }


@router.get("/conversations")
def conversations(state=memory):
    return [
        dict(
            id="active",
            summary=summary(current(state)),
            turns=len(state.get("history", [])),
        )
    ] + [
        dict(id=k, turns=len(v["history"]))
        for k, v in state.get("archives", {}).items()
    ]


@router.get("/conversations/{id}")
def conversation(id: str, state=memory):
    if id != "active":
        if id in state.get("archives", {}):
            return state["archives"][id]
        raise HTTPException(404)
    return {k: state.get(k, []) for k in ["history", "scenarios", "feedback", "last"]}


@router.delete("/conversations/{id}")
def delete(id: str, state=memory):
    if id != "active":
        if state.get("archives", {}).pop(id, None) is not None:
            return {"deleted": id}
        raise HTTPException(404)
    for k in ["history", "last", "last_nonempty", "pending", "skips", "scenarios", "previous_ids"]:
        state.pop(k, None)
    return {"deleted": id}
