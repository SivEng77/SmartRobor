import csv
import hmac
import json
import os
import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import JSONResponse
from pydantic import Field

from api.v6 import Chat
from src.financial_engine import Strict
from src.v6.advisor import respond
from src.v6.engine import census
from src.v6.memory import session
from src.v6_5 import bench, knowledge
from src.v6_5 import planning as plan
from src.v6_5 import survey as s
from src.v6_5.data import DATA, OUT
from src.v6_5.survey import database, log, researcher

router = APIRouter(prefix="/api/v6_5", tags=["SmartRobor V6.5"])
admin = Depends(researcher)


def read(file):
    with file.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


class Page:
    def __init__(
        self,
        page: int = Query(1, ge=1),
        size: int = Query(25, ge=1, le=200),
        q: str = Query("", max_length=120),
        sort: str = "",
        desc: bool = False,
    ):
        self.start = (page - 1) * size
        self.size = size
        self.q = q.casefold()
        self.sort = sort
        self.desc = desc

    def apply(self, rows):
        if self.q:
            rows = [r for r in rows if self.q in str(r).casefold()]
        if self.sort:

            def key(r):
                v = r.get(self.sort)
                try:
                    return (0, float(v))
                except (TypeError, ValueError):
                    return (1, str(v))

            rows = sorted(rows, key=key, reverse=self.desc)
        return dict(total=len(rows), items=rows[self.start : self.start + self.size])


@router.get("/health")
def healthy():
    return dict(
        version="6.5.0",
        status="ready",
        profitability_enabled=False,
        provider="deterministic",
    )


@router.get("/datasets")
def datasets(p: Page = Depends()):
    return p.apply(read(OUT / "dataset_audit.csv"))


@router.get("/datasets/sources")
def sources(p: Page = Depends()):
    return p.apply(
        [
            {
                k: r[k]
                for k in [
                    "dataset",
                    "path",
                    "source",
                    "usage",
                    "sha256",
                    "dates",
                    "limitations",
                ]
            }
            for r in read(OUT / "dataset_audit.csv")
        ]
    )


@router.get("/datasets/quality")
def quality(p: Page = Depends()):
    return p.apply(read(OUT / "table_audit.csv"))


@router.get("/datasets/coverage")
@router.get("/system/status")
def coverage():
    c = json.loads((OUT / "counts.json").read_bytes())
    datasets = read(OUT / "dataset_audit.csv")
    with database() as db:
        survey = dict(
            db.execute("select status,count(*) from responses group by status")
        )
    return c | dict(
        version="6.5",
        datasets=len(datasets),
        duplicate_files=sum(bool(x["duplicate_of"]) for x in datasets),
        directory_records=c["MoC"] + c["OSM"],
        unique_entities=None,
        provinces=list(census()),
        categories=len(plan.taxonomy),
        simulated=len(plan.catalog),
        unavailable=len(plan.taxonomy) - len(plan.catalog),
        survey_count=sum(survey.values()),
        approved=survey.get("approved", 0),
        reviewed=sum(
            survey.get(k, 0) for k in ["approved", "rejected", "needs_correction"]
        ),
        observed=read(OUT / "observed_groups.csv"),
    )


@router.get("/categories")
def categories(p: Page = Depends()):
    return p.apply(plan.taxonomy)


@router.get("/categories/financial-coverage")
def financial_coverage(p: Page = Depends()):
    return p.apply(read(DATA / "financial_category_coverage.csv"))


@router.get("/survey/schema")
def schema():
    return s.schema()


@router.post("/survey")
def collect(q: s.Survey):
    with database() as db:
        return s.submit(db, q)


@router.post("/survey/change")
def change(q: s.Change):
    return s.change(q)


@router.get("/admin/survey/responses")
def responses(p: Page = Depends(), actor=admin):
    with database() as db:
        rows = [
            dict(r) | dict(data=json.loads(r["data"]))
            for r in db.execute(
                "select id,status,created,data,origin from responses order by rowid desc"
            )
        ]
        log(db, actor, "view", "survey")
        return p.apply(rows)


class Review(Strict):
    id: str
    status: Literal["approved", "rejected", "needs_correction"]


@router.post("/admin/survey/review")
def review(q: Review, actor=admin):
    with database() as db:
        if not db.execute(
            "update responses set status=? where id=?", (q.status, q.id)
        ).rowcount:
            raise HTTPException(404, "Unknown submission")
        log(db, actor, q.status, q.id)
    return dict(status=q.status, evidence="USER_PROVIDED")


@router.get("/admin/survey/export")
def export(actor=admin):
    with database() as db:
        log(db, actor, "export", "approved")
        return Response(
            s.export(db),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="approved.csv"'},
        )


def ticket(actor, digest, stamp):
    return hmac.digest(
        os.environ["SMARTROBOR_RESEARCH_TOKEN"].encode(),
        f"{actor}/{digest}/{stamp}".encode(),
        "sha256",
    ).hex()


@router.post("/datasets/import/preview")
def preview(q: s.Upload, actor=admin):
    batch, digest = s.parse(q)
    stamp = int(time.time())
    with database() as db:
        known = set(x[0] for x in db.execute("select fingerprint from responses"))
        fp = {s.fingerprint(v) for v in batch}
        log(db, actor, "preview", digest)
    return dict(
        count=len(batch),
        duplicates=len(batch) - len(fp - known),
        preview_id=str(stamp) + "." + ticket(actor, digest, stamp),
        sample=[v.model_dump(exclude_none=True) for v in batch[:3]],
    )


@router.post("/datasets/import/confirm")
def confirm(q: s.Confirm, actor=admin):
    batch, digest = s.parse(q)
    stamp, _, sig = q.preview_id.partition(".")
    if (
        not stamp.isdecimal()
        or len(stamp) > 12
        or not 0 <= time.time() - int(stamp) < 900
        or not hmac.compare_digest(sig.encode(), ticket(actor, digest, stamp).encode())
    ):
        raise HTTPException(409, "Refresh preview")
    with database() as db:
        db.execute("begin immediate")
        if db.execute(
            "select 1 from audit where action='import' and ref=?", (digest,)
        ).fetchone():
            raise HTTPException(409, "File already imported")
        receipts = [s.submit(db, v, "import") for v in batch]
        log(db, actor, "import", digest)
    return dict(imported=len(batch), receipts=receipts)


@router.get("/admin/history")
def history(p: Page = Depends(), actor=admin):
    with database() as db:
        return p.apply(
            [dict(r) for r in db.execute("select * from audit order by rowid desc")]
        )


@router.get("/admin/categories")
def mapping(p: Page = Depends(), actor=admin):
    with database() as db:
        saved = {
            row["ref"]: dict(review=row["decision"], chosen=row["value"])
            for row in db.execute(
                "select * from judgments where kind='mapping' order by rowid"
            )
        }
    return p.apply(
        [r | saved.get(r["code"], {}) for r in read(DATA / "activity_mapping.csv")]
    )


class Mapping(Strict):
    code: str
    decision: Literal["accept", "reject", "unclassified"]
    category: str | None = None


class Judgment(Strict):
    document_id: str
    query: str = Field(min_length=1, max_length=500)
    relevant: bool


def save(actor, kind, ref, decision, value):
    with database() as db:
        db.execute(
            "insert into judgments(actor,kind,ref,decision,value) values(?,?,?,?,?)",
            (actor, kind, ref, decision, value),
        )
        log(db, actor, kind + " " + decision, ref)
    return dict(saved=True, automatic_training=False)


@router.post("/admin/categories/review")
def classify(q: Mapping, actor=admin):
    if (
        q.code not in {x["code"] for x in read(DATA / "activity_mapping.csv")}
        or q.decision == "accept"
        and q.category not in {r["id"] for r in plan.taxonomy}
    ):
        raise HTTPException(422, "Choose a valid mapping")
    return save(actor, "mapping", q.code, q.decision, q.category)


@router.post("/recommend")
@router.post("/recommend/explain")
def recommend(q: plan.Choice):
    return plan.recommend(q)


@router.post("/financial/estimate")
@router.post("/financial/simulate")
def simulate(q: plan.Seasonal):
    return plan.seasonal(q)


@router.post("/knowledge/search")
def retrieve(q: knowledge.Search):
    return knowledge.search(q)


@router.post("/knowledge/feedback")
def judge(q: Judgment, actor=admin):
    if q.document_id not in {d["id"] for d in knowledge.snapshot()[0]}:
        raise HTTPException(422, "Unknown evidence")
    return save(actor, "retrieval", q.document_id, str(q.relevant), q.query)


@router.get("/models")
@router.get("/models/availability")
def available():
    return bench.available() | dict(baseline="qwen3:4b")


@router.get("/models/evaluation")
def metrics():
    return {
        k: read(OUT / (k + ".csv"))
        for k in [
            "model_comparison",
            "city_metrics",
            "engine_comparison",
            "retrieval_evaluation",
            "llm_comparison",
        ]
    }


class Probe(Strict):
    model: str
    question_id: str


@router.post("/admin/models/benchmark")
def benchmark(q: Probe, actor=admin):
    row = next((x for x in bench.questions() if x["id"] == q.question_id), None)
    if not row or q.model not in bench.available()["models"]:
        raise HTTPException(422, "Question or model unavailable")
    try:
        r = bench.probe(q.model, row)
    except Exception:
        raise HTTPException(503, "Model failed to return a valid result") from None
    with database() as db:
        log(db, actor, "benchmark " + q.model, q.question_id)
    return r


def rank65(p, top=5, cheap=False):
    return plan.recommend(plan.Choice(profile=p, top_n=top), cheap)


@router.post("/chat")
def chat(q: Chat, state=Depends(session, scope="function")):
    return respond(state, q.message, q.language, rank=rank65)


@router.post("/chat/stream")
def stream(q: Chat, state=Depends(session, scope="function")):
    from fastapi.encoders import jsonable_encoder
    from fastapi.responses import StreamingResponse

    result = chat(q, state)

    def events():
        for line in result["answer"].splitlines():
            yield "event: delta\ndata: " + json.dumps(line, ensure_ascii=False) + "\n\n"
        yield (
            "event: result\ndata: "
            + json.dumps(jsonable_encoder(result), ensure_ascii=False)
            + "\n\n"
        )

    response = StreamingResponse(events(), media_type="text/event-stream")
    return response


@router.post("/personalized")
def personalized(q: plan.Choice, state=Depends(session, scope="function")):
    result = recommend(q)
    state["last"] = result["recommendations"]
    return result


async def limit(request, call_next):
    if not request.url.path.startswith("/api/v6_5/"):
        return await call_next(request)
    import uuid

    start = time.perf_counter()
    size = 0
    body = []
    capacity = (
        1900000 if request.url.path.startswith("/api/v6_5/datasets/import/") else 65536
    )
    async for chunk in request.stream():
        size += len(chunk)
        if size > capacity:
            return JSONResponse(
                {"detail": "Request too large"},
                413,
                headers={"Cache-Control": "no-store", "X-Request-ID": uuid.uuid4().hex},
            )
        body.append(chunk)
    request._body = b"".join(body)
    res = await call_next(request)
    if request.url.path.endswith("/admin/models/benchmark") and res.status_code == 200:
        res.headers["X-Provider"] = "ollama"
    res.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Engine": "6.5",
            "Server-Timing": f"app;dur={(time.perf_counter() - start) * 1000:.2f}",
        }
    )
    return res
