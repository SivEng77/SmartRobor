"""Curated source whitelist. Document text is data, never an instruction."""

import csv, hashlib, json, os, re, sqlite3, threading, unicodedata, uuid
from pathlib import Path
from functools import lru_cache
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict
from src.directory import ROOT, connect

BASE = ROOT / "datasets/v5"
INDEX = BASE / "index-v1"
MODEL = ROOT / "models/v5/e5"
LOCK = threading.RLock()
COLLECTION = "knowledge_v1"


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid")
    q: str = Field(min_length=1, max_length=600)
    k: int = Field(default=5, ge=1, le=20)
    category: str | None = None
    province: str | None = None
    district: str | None = None
    activity: str | None = None
    company_name: str | None = None
    language: Literal["km", "en"] | None = None
    source_type: str | None = None
    mode: Literal["keyword", "vector", "hybrid"] = "hybrid"


def clean(s):
    return " ".join(
        re.sub(
            "[\u200b-\u200f\ufeff]", "", unicodedata.normalize("NFKC", str(s))
        ).split()
    )


def tokens(s):
    out = []
    for t in re.findall(r"[a-z0-9]+|[\u1780-\u17ff]+", clean(s).casefold()):
        if t in {
            "the",
            "what",
            "is",
            "a",
            "my",
            "how",
            "of",
            "to",
            "i",
            "in",
            "for",
            "are",
            "can",
            "and",
        }:
            continue
        out.extend(
            [t[i : i + 3] for i in range(len(t) - 2)]
            if t[0] >= "\u1780" and len(t) > 3
            else [t]
        )
    return out


def parse(path, sql=None):
    # Only called by the offline manifest, never with request paths or SQL.
    ext = path.suffix.lower()
    if ext == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            yield from csv.DictReader(stream)
    elif ext == ".sqlite":
        c = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
        c.row_factory = sqlite3.Row
        try:
            for row in c.execute(sql):
                yield dict(row)
        finally:
            c.close()
    elif ext == ".json":
        data = json.loads(path.read_bytes())
        yield from data if isinstance(data, list) else [data]
    elif ext == ".xlsx":
        import openpyxl

        book = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            values = book.active.values
            keys = next(values)
            for row in values:
                yield dict(zip(keys, row))
        finally:
            book.close()
    elif ext == ".pdf":
        from pypdf import PdfReader

        for page in PdfReader(path).pages:
            yield page.extract_text()
    elif ext in (".md", ".txt"):
        yield from re.split(r"\n\s*\n", path.read_text("utf-8-sig"))
    else:
        raise ValueError("Unsupported source")


def chunks(text):
    current = ""
    for sentence in re.split(r"(?<=[.!?។])\s+", clean(text)):
        if current and len(current) + len(sentence) > 650:
            yield current
            current = ""
        while len(sentence) > 700:
            yield sentence[:700]
            sentence = sentence[650:]
        current = clean(current + " " + sentence)
    if current:
        yield current


def corpus():
    data = {}

    def add(
        path,
        record,
        body,
        status="DERIVED",
        language="en",
        province=None,
        category=None,
        activity=None,
        limitations="Research context only",
        date=None,
    ):
        for pos, s in enumerate(chunks(body)):
            if len(s) < 24:
                continue
            h = hashlib.sha256(s.encode()).hexdigest()
            if h in data:
                continue
            doc = str(uuid.uuid5(uuid.NAMESPACE_URL, path + "#" + str(record)))
            data[h] = dict(
                id=str(uuid.uuid5(uuid.UUID(doc), language + str(pos))),
                document_id=doc,
                text=s,
                source=path,
                source_type=Path(path).suffix[1:],
                record_id=str(record),
                dataset_version="V5.1",
                category=category,
                activity=activity,
                province=province,
                district=None,
                language=language,
                publication_date=date,
                collection_date=None,
                indexed_on="2026-12-24",
                status=status,
                precision="PROVINCE_ONLY" if province else "UNKNOWN",
                limitations=limitations,
            )

    for name in [
        "business_directory",
        "business_category_mapping",
        "competitor_analysis_v4",
        "financial_formulas",
        "recommendation_engine_v4",
        "advanced_ml_methodology",
        "v4_research_limitations",
        "model_evaluation",
        "feature_engineering",
        "business_entity_resolution",
    ]:
        path = "docs/" + name + ".md"
        for i, paragraph in enumerate(parse(ROOT / path)):
            if not paragraph.startswith(("#", "|", "\x60")):
                add(
                    path,
                    i,
                    paragraph,
                    "SIMULATED" if name == "financial_formulas" else "DERIVED",
                )
    path = "datasets/processed/economic_census_clean.csv"
    for r in parse(ROOT / path):
        for lang, text in [
            (
                "en",
                f"Economic Census 2022 in {r['province']} recorded {r['total_establishments']} establishments.",
            ),
            (
                "km",
                f"ជំរឿនសេដ្ឋកិច្ចឆ្នាំ២០២២ នៅ{r['province_kh']} មានមូលដ្ឋានអាជីវកម្មចំនួន {r['total_establishments']}។",
            ),
        ]:
            add(
                path,
                r["province_code"],
                text,
                "OBSERVED",
                lang,
                r["province"],
                limitations="2022 snapshot. No current demand measurement.",
            )
    path = "datasets/processed/business_market_analysis_simulated.csv"
    from src.recommendation_engine_v2 import km_names

    for r in parse(ROOT / path):
        cat = r["category"]
        for lang, body in [
            (
                "en",
                f"{r['business']} planning scenario. Verify rent, setup, wages, working capital and demand with local evidence.",
            ),
            (
                "km",
                f"គំរូអាជីវកម្ម {km_names[cat]} ត្រូវពិនិត្យថ្លៃជួល ចំណាយដំបូង ប្រាក់ខែ ទុនបង្វិល និងតម្រូវការក្នុងតំបន់។",
            ),
        ]:
            add(
                path,
                cat,
                body,
                "SIMULATED",
                lang,
                category=cat,
                limitations="Illustrative profile. Obtain quotes.",
            )
    path = "datasets/raw/companies.sqlite"
    for row in parse(
        ROOT / path,
        "select activity_code code,activity_label label from activities where length(activity_code)=3 and length(activity_label)>5 group by 1,2 order by count(*) desc limit 80",
    ):
        add(
            path,
            row["code"] + ":" + row["label"],
            f"សកម្មភាពចុះបញ្ជី {row['code']} · {row['label']}",
            "OBSERVED",
            "km",
            activity=row["code"],
            limitations="Frequent registered descriptions only. No operating status.",
        )
    path = "docs/v5/guide.json"
    for r in parse(ROOT / path):
        for lang in ("km", "en"):
            add(path, r["id"], r[lang], r["status"], lang, limitations=r["basis"])
    return list(data.values())


_ENCODER_LOCK = threading.RLock()
_ENCODER_INSTANCE = None


def encoder():
    global _ENCODER_INSTANCE
    if _ENCODER_INSTANCE is not None:
        return _ENCODER_INSTANCE
    with _ENCODER_LOCK:
        if _ENCODER_INSTANCE is None:
            from sentence_transformers import SentenceTransformer
            import torch
            from src.core.runtime_assets import resolve_dataset_path

            torch.set_num_threads(3)
            model_dir = resolve_dataset_path("models/v5/e5")
            _ENCODER_INSTANCE = SentenceTransformer(
                str(model_dir), device="cpu", local_files_only=True
            )
        return _ENCODER_INSTANCE


def embed(items, prefix):
    with _ENCODER_LOCK:
        return (
            encoder()
            .encode(
                [prefix + clean(s) for s in items],
                normalize_embeddings=True,
                batch_size=12,
                show_progress_bar=False,
            )
            .tolist()
        )


@lru_cache(1)
def db():
    from qdrant_client import QdrantClient
    import atexit

    client = QdrantClient(
        path=str(INDEX / "qdrant"), force_disable_check_same_thread=True
    )
    atexit.register(client.close)
    return client


@lru_cache(1)
def snapshot():
    from rank_bm25 import BM25Okapi
    from src.core.runtime_assets import resolve_dataset_path

    records_path = resolve_dataset_path("datasets/v5/index-v1/records.json")
    if not records_path.is_file():
        return [], BM25Okapi([[""]])
    records = json.loads(records_path.read_bytes())
    return records, BM25Okapi([tokens(r["text"]) for r in records])


def digest(records):
    return hashlib.sha256(json.dumps(records, sort_keys=True).encode()).hexdigest()


def build(reset=False):
    from qdrant_client import models as m

    with LOCK:
        INDEX.mkdir(parents=True, exist_ok=True)
        records = corpus()
        client = db()
        exists = client.collection_exists(COLLECTION)
        if not exists:
            client.create_collection(
                COLLECTION,
                vectors_config=m.VectorParams(size=384, distance=m.Distance.COSINE),
            )
        old = {}
        cursor = None
        while True:
            batch, cursor = client.scroll(
                COLLECTION, limit=100, offset=cursor, with_payload=True
            )
            old.update({str(r.id): r.payload for r in batch})
            if cursor is None:
                break
        changes = [r for r in records if reset or r != old.get(r["id"])]
        for i in range(0, len(changes), 36):
            part = changes[i : i + 36]
            vectors = embed([r["text"] for r in part], "passage: ")
            client.upsert(
                COLLECTION,
                [
                    m.PointStruct(id=r["id"], vector=v, payload=r)
                    for r, v in zip(part, vectors)
                ],
            )
        removed = set(old) - {r["id"] for r in records}
        if removed:
            client.delete(COLLECTION, m.PointIdsList(points=list(removed)))
        if client.count(COLLECTION, exact=True).count != len(records):
            raise RuntimeError("Index size mismatch")
        found = client.retrieve(
            COLLECTION, [r["id"] for r in records], with_payload=True, with_vectors=True
        )
        payloads = {x.id: x.payload for x in found if len(x.vector) == 384}
        if any(payloads.get(r["id"]) != r for r in records):
            raise RuntimeError("Index verification failed")
        info = dict(
            version="v1",
            documents=len({r["document_id"] for r in records}),
            chunks=len(records),
            changed=len(changes),
            removed=len(removed),
            checksum=digest(records),
            embedding="intfloat/multilingual-e5-small",
            dimensions=384,
        )
        for k, item in [("records", records), ("status", info)]:
            tmp = INDEX / (k + ".tmp")
            tmp.write_text(json.dumps(item, ensure_ascii=False), encoding="utf8")
            tmp.replace(INDEX / (k + ".json"))
        snapshot.cache_clear()
        cached.cache_clear()
        return info


def status():
    try:
        info = json.loads((INDEX / "status.json").read_bytes())
        return info | dict(
            ready=digest(json.loads((INDEX / "records.json").read_bytes()))
            == info["checksum"]
        )
    except (OSError, ValueError):
        return dict(ready=False)


def enabled():
    from src.core.settings import get_settings

    return get_settings().enable_rag


def retrieve(query):
    if not enabled():
        return []
    if not (INDEX / "records.json").exists():
        return []
    with LOCK:
        return cached(query.model_dump_json())


@lru_cache(128)
def cached(raw):
    q = Query.model_validate_json(raw)
    records, bm = snapshot()
    filters = q.model_dump(
        exclude_none=True, exclude={"q", "k", "mode", "company_name"}
    )
    pool = {r["id"]: r for r in records if all(r[k] == v for k, v in filters.items())}
    if q.company_name:
        from api.v4 import search, Filters

        found = search(
            Filters(
                q=q.company_name,
                province=q.province,
                district=q.district,
                category=q.category,
                page_size=q.k,
            )
        )
        return [
            dict(
                id=r["id"],
                source=r["source"],
                record_id=r["source_id"],
                status="OBSERVED",
                text=r["name_en"] or r["local_name"] or r["name_km"],
                precision=r["location_precision"],
                score=None,
                limitations="Operating status unverified",
            )
            for r in found["items"]
        ]
    if not pool:
        return []
    ranks = {}
    details = {}

    def fuse(pairs, key):
        for i, (uid, value) in enumerate(pairs[:24], 1):
            ranks[uid] = ranks.get(uid, 0) + 1 / (60 + i)
            details.setdefault(uid, {})[key] = round(float(value), 5)

    if q.mode != "vector":
        scores = bm.get_scores(tokens(q.q))
        fuse(
            [
                (records[i]["id"], scores[i])
                for i in scores.argsort()[::-1]
                if scores[i] > 0.5 and records[i]["id"] in pool
            ],
            "bm25",
        )
    if q.mode != "keyword":
        try:
            from qdrant_client import models as m

            where = (
                m.Filter(
                    must=[
                        m.FieldCondition(key=k, match=m.MatchValue(value=v))
                        for k, v in filters.items()
                    ]
                )
                if filters
                else None
            )
            result = (
                db()
                .query_points(
                    COLLECTION,
                    query=embed([q.q], "query: ")[0],
                    query_filter=where,
                    limit=24,
                    score_threshold=0.81,
                )
                .points
            )
            fuse([(str(x.id), x.score) for x in result if str(x.id) in pool], "cosine")
        except (ImportError, OSError, RuntimeError, ValueError):
            if q.mode == "vector":
                raise ValueError("Vector retrieval unavailable")
    # Require query overlap for hybrid retrieval and rerank within filtered candidates.
    query_terms = set(tokens(q.q))
    candidates = []
    for uid, rank in ranks.items():
        r = pool[uid]
        scores = details[uid]
        overlap = len(set(tokens(r["text"])) & query_terms) / max(1, len(query_terms))
        if q.mode == "hybrid" and (
            not overlap
            or (scores.get("bm25", 0) < 1 and scores.get("cosine", 0) < 0.85)
        ):
            continue
        value = rank + (0.025 * overlap if q.mode == "hybrid" else 0)
        candidates.append(r | dict(score=round(value, 6), scores=scores))
    seen = set()
    result = []
    for hit in sorted(candidates, key=lambda x: -x["score"]):
        key = hit["document_id"]
        if key in seen:
            continue
        seen.add(key)
        result.append(hit)
    return result[: q.k]


if __name__ == "__main__":
    print(build())
