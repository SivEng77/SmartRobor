import asyncio
import json, os, platform, time, threading, psutil
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.encoders import jsonable_encoder
from pydantic import ValidationError
from src.directory import ROOT
from api.v4 import Filters, admin
from src.v5 import service as s, knowledge as kb
from src.v5.llm import providers as llm
from src.v5.reports import Report, render, pdf, sections
from src.v5.intent import extract

BUCKET = {}
LOCK = threading.Lock()


def limit(request: Request, response: Response):
    start = time.monotonic()
    key = request.client.host if request.client else "local"
    with LOCK:
        bucket = [t for t in BUCKET.get(key, []) if t > start - 60]
        if len(bucket) >= int(os.getenv("V5_RATE_LIMIT", "120")):
            raise HTTPException(429, "Too many requests", headers={"Retry-After": "60"})
        BUCKET[key] = bucket + [start]
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(
    prefix="/api/v5", tags=["SmartRobor V5"], dependencies=[Depends(limit)]
)


@router.get("/health")
def health():
    return dict(version="5.1.0", status="ok", profitability_enabled=False)


@router.get("/providers")
@router.get("/models/status")
def providers():
    return llm.status() | dict(
        profitability_enabled=False, embedding=kb.status().get("embedding")
    )


@router.get("/knowledge/status")
def status():
    return kb.status() | dict(enabled=kb.enabled())


@router.get("/system/info")
def system():
    return dict(
        cpu_cores=psutil.cpu_count(logical=False),
        threads=os.cpu_count(),
        python=platform.python_version(),
        available_memory_mb=psutil.virtual_memory().available // 1048576,
        process_mb=psutil.Process().memory_info().rss // 1048576,
    )


@router.get("/evaluation")
def evaluation():
    p = ROOT / "reports/v5/evaluation.json"
    return json.loads(p.read_bytes()) if p.exists() else {"status": "unavailable"}


@router.post("/intent/extract")
def intent(q: s.Chat):
    return extract(q.message, q.context, q.language)


@router.post("/chat")
def chat(q: s.Chat):
    return s.chat(q)


@router.post("/chat/stream")
def stream(q: s.Chat):
    async def events():
        yield "event: start\ndata: {}\n\n"
        try:
            stop = threading.Event()
            token = llm.stream_stop.set(stop)
            try:
                result = await asyncio.to_thread(s.chat, q)
            finally:
                stop.set()
                llm.stream_stop.reset(token)
            for i in range(0, len(result["answer"]), 24):
                await asyncio.sleep(0.012)
                yield (
                    "event: delta\ndata: "
                    + json.dumps(result["answer"][i : i + 24])
                    + "\n\n"
                )
            yield (
                "event: result\ndata: "
                + json.dumps(jsonable_encoder(result), allow_nan=False)
                + "\n\n"
            )
        except Exception as exc:
            code = (
                exc.status_code
                if isinstance(exc, HTTPException)
                else 422
                if isinstance(exc, ValueError)
                else 503
            )
            yield (
                "event: error\ndata: "
                + json.dumps(
                    dict(status=code, detail="Check inputs or service availability")
                )
                + "\n\n"
            )

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.post("/recommend")
@router.post("/explain")
def recommend(q: s.Ranking):
    return s.direct(q)


@router.post("/business/compare")
def compare(q: s.Comparison):
    return s.direct(q, "compare_businesses")


@router.post("/business/search")
def businesses(q: Filters):
    return s.v4.search(q, near=q.source == "OSM" and q.latitude is not None)


@router.post("/suppliers/search")
def suppliers(q: Filters):
    return s.execute("search_suppliers", q.model_dump())


@router.post("/knowledge/search")
def knowledge(q: kb.Query):
    return dict(items=kb.retrieve(q), enabled=kb.enabled())


@router.post("/business-report")
def report(q: Report):
    result = s.direct(q)
    result["sections"] = sections(q, result)
    if q.format == "json":
        return result
    html = render(result["sections"], q.language)
    headers = {
        "Content-Disposition": f'attachment; filename="SmartRobor-V5.{q.format}"',
        "Cache-Control": "no-store",
    }
    if q.format == "html":
        return HTMLResponse(html, headers=headers)
    try:
        return Response(pdf(html), media_type="application/pdf", headers=headers)
    except Exception:
        raise HTTPException(503, "PDF renderer unavailable") from None


@router.post("/admin/knowledge/reindex", dependencies=[Depends(admin)])
def reindex():
    return kb.build(True)


@router.post("/admin/knowledge/refresh", dependencies=[Depends(admin)])
def refresh():
    return kb.build()
