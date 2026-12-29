"""Consent-gated local survey store. No uploads are executed or kept on disk."""

import base64
import csv
import hashlib
import io
import json
import os
import secrets
import sqlite3
import zipfile
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import Header, HTTPException
from pydantic import Field, model_validator

from src.financial_engine import Amount, Strict

from .data import ROOT, province
from .planning import taxonomy

Text = Annotated[str, Field(min_length=1, max_length=240)]


class Survey(Strict):
    category: Text
    province: Text
    district: Text | None = None
    commune: Text | None = None
    operating_months: int | None = Field(None, ge=0, le=2400)
    size: Text | None = None
    employees: int | None = Field(None, ge=0)
    status: Literal["operating", "paused", "closed"] | None = None
    observation_month: str | None = Field(None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    currency: Literal["USD", "KHR"] | None = None
    initial_investment: Amount | None = None
    equipment: Amount | None = None
    inventory: Amount | None = None
    setup: Amount | None = None
    deposit: Amount | None = None
    working_capital: Amount | None = None
    rent: Amount | None = None
    salaries: Amount | None = None
    electricity: Amount | None = None
    water: Amount | None = None
    internet: Amount | None = None
    transport: Amount | None = None
    marketing: Amount | None = None
    materials: Amount | None = None
    other: Amount | None = None
    monthly_sales: Amount | None = None
    daily_customers: int | None = Field(None, ge=0)
    selling_price: Amount | None = None
    days: int | None = Field(None, ge=0, le=31)
    cogs: Amount | None = None
    seasonality: Text | None = None
    reported_profit: Decimal | None = Field(
        None, ge=-(10**13), le=10**13, decimal_places=2
    )
    profitability: Literal["profit", "loss", "even", "unknown"] | None = None
    expansion: Text | None = None
    closure_date: date | None = None
    closure_reason: Text | None = None
    challenges: Text | None = None
    consent: bool = Field(strict=True)

    @model_validator(mode="after")
    def check(self):
        if not self.consent:
            raise ValueError("Consent required")
        if not province(self.province):
            raise ValueError("Invalid province")
        self.province = province(self.province)
        if self.category not in {x["id"] for x in taxonomy}:
            raise ValueError("Invalid category")
        if self.closure_date and (
            self.status != "closed" or self.closure_date > date.today()
        ):
            raise ValueError("Invalid closure date")
        if (
            self.observation_month
            and self.observation_month > date.today().isoformat()[:7]
        ):
            raise ValueError("Future month")
        if (
            any(isinstance(v, Decimal) for v in self.__dict__.values())
            and not self.currency
        ):
            raise ValueError("Currency required")
        for v in self.__dict__.values():
            if isinstance(v, str) and (
                v.lstrip().startswith(("=", "+", "-", "@"))
                or any(ord(c) < 32 for c in v)
            ):
                raise ValueError("Invalid text")
        return self


labels = "ប្រភេទអាជីវកម្ម|រាជធានី ឬខេត្ត|ស្រុក ឬខណ្ឌ|ឃុំ ឬសង្កាត់|រយៈពេលប្រតិបត្តិការ (ខែ)|ទំហំអាជីវកម្ម|ចំនួនបុគ្គលិក|ស្ថានភាព|ខែសង្កេត (YYYY-MM)|រូបិយប័ណ្ណ|ទុនវិនិយោគដំបូង|ឧបករណ៍|ស្តុកដំបូង|ថ្លៃរៀបចំ|ប្រាក់កក់|ទុនបង្វិលដំបូង|ថ្លៃជួល|ប្រាក់ខែ|ភ្លើង|ទឹក|អ៊ីនធឺណិត|ដឹកជញ្ជូន|ផ្សព្វផ្សាយ|វត្ថុធាតុដើម|ចំណាយផ្សេងៗ|ការលក់ប្រចាំខែ|អតិថិជនប្រចាំថ្ងៃ|តម្លៃលក់មធ្យម|ថ្ងៃបើកក្នុងមួយខែ|ថ្លៃដើមទំនិញលក់|ការលក់តាមរដូវ|ប្រាក់ចំណេញប្រចាំខែ|ចំណេញ ឬខាត|ការពង្រីក|ថ្ងៃបិទ|មូលហេតុបិទ|បញ្ហាប្រឈម|យល់ព្រមប្រើសម្រាប់ការស្រាវជ្រាវ".split(
    "|"
)
sections = [0, 10, 16, 25, 31, 37, 38]


def schema():
    keys = list(Survey.model_fields)
    assert len(keys) == len(labels)
    return dict(
        fields=[
            dict(
                key=k,
                en=k.replace("_", " ").capitalize(),
                km=labels[i],
                step=next(j for j in range(6) if sections[j] <= i < sections[j + 1]),
            )
            for i, k in enumerate(keys)
        ],
        schema=Survey.model_json_schema(),
    )


def researcher(x_research_token: str = Header(default="")):
    key = os.getenv("SMARTROBOR_RESEARCH_TOKEN", "")
    if len(key) < 32 or not secrets.compare_digest(
        key.encode(), x_research_token.encode()
    ):
        raise HTTPException(403, "Researcher authorization required")
    return hashlib.sha256(key.encode()).hexdigest()[:16]


@contextmanager
def database():
    path = os.getenv("V65_SURVEY_DB", str(ROOT / ".workbook/v65/private.sqlite"))
    from pathlib import Path

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        db.executescript("""pragma secure_delete=on;
  create table if not exists responses(id text primary key, secret text, fingerprint text, data text, status text, created text default current_timestamp, origin text);
  create table if not exists audit(at text default current_timestamp, actor text, action text, ref text);
  create table if not exists judgments(at text default current_timestamp, actor text, kind text, ref text, decision text, value text);
  """)
        with db:
            yield db
    finally:
        db.close()


def log(db, actor, action, ref):
    db.execute(
        "insert into audit(actor,action,ref) values(?,?,?)", (actor, action, ref)
    )


def fingerprint(q):
    obj = q.model_dump(mode="json", exclude_none=True)
    for k, v in q.__dict__.items():
        if isinstance(v, Decimal):
            obj[k] = str(v.normalize()) if v else "0"
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def submit(db, q, origin="web"):
    if not db.in_transaction:
        db.execute("begin immediate")
    id = secrets.token_hex(12)
    token = secrets.token_urlsafe(32)
    fp = fingerprint(q)
    status = (
        "duplicate_review"
        if db.execute("select 1 from responses where fingerprint=?", (fp,)).fetchone()
        else "pending"
    )
    db.execute(
        "insert into responses(id,secret,fingerprint,data,status,origin) values(?,?,?,?,?,?)",
        (
            id,
            hashlib.sha256(token.encode()).hexdigest(),
            fp,
            q.model_dump_json(exclude_none=True),
            status,
            origin,
        ),
    )
    log(db, origin, "submitted", id)
    return dict(id=id, receipt=token, submitted=True, evidence_status="USER_PROVIDED")


class Change(Strict):
    id: str
    receipt: str
    action: Literal["correct", "withdraw"]
    replacement: Survey | None = None


def change(q):
    with database() as db:
        secret = hashlib.sha256(q.receipt.encode()).hexdigest()
        if not db.execute(
            "select 1 from responses where id=? and secret=?", (q.id, secret)
        ).fetchone():
            raise HTTPException(404, "Unknown receipt")
        if q.action == "withdraw":
            db.execute("delete from responses where id=?", (q.id,))
        elif q.replacement:
            db.execute(
                "update responses set data=?,fingerprint=?,status='correction' where id=?",
                (
                    q.replacement.model_dump_json(exclude_none=True),
                    fingerprint(q.replacement),
                    q.id,
                ),
            )
        else:
            raise HTTPException(422, "Replacement required")
        log(db, "participant", q.action, q.id)
    return dict(action=q.action, ok=True)


class Upload(Strict):
    format: Literal["csv", "xlsx"]
    content: str = Field(max_length=1800000)


class Confirm(Upload):
    preview_id: str


def parse(q):
    try:
        raw = base64.b64decode(q.content, validate=True)
        if q.format == "csv":
            rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig")), strict=True))
        else:
            import openpyxl
            from defusedxml import ElementTree

            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if (
                    len(z.infolist()) > 100
                    or sum(i.file_size for i in z.infolist()) > 8000000
                ):
                    raise ValueError()
                for name in z.namelist():
                    if (
                        name.lower().endswith((".bin", ".vba"))
                        or "externalLinks" in name
                    ):
                        raise ValueError()
                    if name.startswith("xl/worksheets/") and name.endswith(".xml"):
                        for e in ElementTree.fromstring(z.read(name)).iter():
                            if e.tag.split("}")[-1] == "f":
                                raise ValueError()
            wb = openpyxl.load_workbook(
                io.BytesIO(raw), read_only=True, data_only=False, keep_links=False
            )
            ws = wb["Responses"]
            if (ws.max_row or 0) > 501 or (ws.max_column or 0) > 45:
                raise ValueError()
            rows = []
            for row in ws.iter_rows(max_col=45, max_row=502, values_only=True):
                if any(v is not None for v in row):
                    rows.append(list(row))
            wb.close()
            if rows:
                while rows[0] and rows[0][-1] is None:
                    rows[0].pop()
                if any(any(v is not None for v in r[len(rows[0]) :]) for r in rows[1:]):
                    raise ValueError()
                rows = [r[: len(rows[0])] for r in rows]
        if not 2 <= len(rows) <= 501:
            raise ValueError()
        keys = rows[0]
        if len(set(keys)) != len(keys) or set(keys) - Survey.model_fields.keys():
            raise ValueError()
        batch = []
        for fields in rows[1:]:
            if len(keys) != len(fields):
                raise ValueError()
            d = {k: v for k, v in zip(keys, fields) if v not in (None, "")}
            if str(d.get("consent")).lower() == "true":
                d["consent"] = True
            batch.append(Survey(**d))
        return batch, hashlib.sha256(raw).hexdigest()
    except Exception:
        raise HTTPException(
            422,
            "Invalid survey import. Check headers, consent, units, formulas and row limits.",
        ) from None


def export(db):
    stream = io.StringIO()
    keys = (
        [
            "id",
            "created",
            "origin",
            "category",
            "province",
            "currency",
            "operating_months",
            "employees",
            "observation_month",
            "status",
        ]
        + [k for k in list(Survey.model_fields)[10:32] if k != "seasonality"]
        + ["evidence_status"]
    )
    writer = csv.DictWriter(
        stream, fieldnames=keys, extrasaction="ignore", quoting=csv.QUOTE_ALL
    )
    writer.writeheader()
    for row in db.execute("select * from responses where status='approved'"):
        d = json.loads(row["data"]) | dict(
            id=row["id"],
            created=row["created"],
            origin=row["origin"],
            evidence_status="USER_PROVIDED",
        )
        writer.writerow(
            {
                k: (
                    "'" + v
                    if isinstance(v, str)
                    and v.lstrip().startswith(("=", "+", "-", "@"))
                    and k != "reported_profit"
                    else v
                )
                for k, v in d.items()
            }
        )
    return stream.getvalue()
