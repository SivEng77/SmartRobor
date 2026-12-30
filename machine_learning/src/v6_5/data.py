"""Local immutable inputs and provenance contracts."""

import json
import sqlite3
import unicodedata
from datetime import date
from pathlib import Path
from typing import Literal, Protocol

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field

from src.core.runtime_assets import resolve_dataset_path
from src.directory import ROOT
from src.v6.engine import census

OUT = ROOT / "reports/v6_5"
DATA = resolve_dataset_path("datasets/processed/v6_5")


class Provenance(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    source_id: str
    original_record_id: str
    dataset_version: str
    collection_date: date | None = None
    observation_date: date | None = None
    geographic_precision: str
    evidence_status: Literal[
        "OBSERVED",
        "VERIFIED",
        "USER_PROVIDED",
        "DERIVED",
        "SIMULATED",
        "UNVERIFIED",
        "UNAVAILABLE",
    ]
    currency: Literal["USD", "KHR"] | None = None
    unit: str
    validation_status: str


class Business(Provenance):
    name: str
    category: str | None = None


class BusinessCategory(Provenance):
    parent: str | None = None
    name_en: str | None = None
    name_km: str | None = None
    synonyms: list[str] = Field(default_factory=list)


class BusinessActivity(Provenance):
    code: str
    description: str


class BusinessLocation(Provenance):
    province: str | None = None
    district: str | None = None
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)


class BusinessFinancialObservation(Provenance):
    business_type: str
    field: str
    amount: float | None = None


class BusinessMarketObservation(Provenance):
    indicator: str
    value: float | None = None


class BusinessRegistration(Business):
    registration_status: str


class SupplierCandidate(Business):
    match_reason: str


class EconomicIndicator(BusinessMarketObservation):
    period: str


class DataQualityRecord(Provenance):
    missing_pct: float = Field(ge=0, le=100)
    duplicate_pct: float = Field(ge=0, le=100)


class PostgreSQLSource(Protocol):
    def read_snapshot(self, source_id: str, version: str) -> pd.DataFrame: ...


def normalize(s):
    return " ".join(
        unicodedata.normalize("NFKC", s).casefold().replace("\u200b", "").split()
    )


def province(s):
    names = {
        normalize(x): k for k, r in census().items() for x in [k, r["province_kh"]]
    }
    return (names | {"siemreap": "Siem Reap", "sihanoukville": "Preah Sihanouk"}).get(
        normalize(s)
    )


def load_local(path, table=None):
    path = Path(path)
    if path.suffix == ".csv":
        return pd.read_csv(path)
    if path.suffix == ".json":
        return pd.json_normalize(json.loads(path.read_bytes()))
    if path.suffix == ".xlsx":
        return pd.read_excel(path, engine="calamine", sheet_name=table or 0)
    if path.suffix == ".sqlite":
        with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as c:
            if not c.execute(
                "select 1 from sqlite_master where type='table' and name=?", (table,)
            ).fetchone():
                raise ValueError("Unknown table")
            return pd.read_sql_query(
                'select * from "' + table.replace('"', '""') + '"', c
            )
    raise ValueError("Unsupported format")


def quality(df):
    if df.empty:
        return dict(rows=0, missing_pct=None, duplicate_pct=None)
    return dict(
        rows=len(df),
        missing_pct=100 * df.isna().sum().sum() / df.size,
        duplicate_pct=100 * df.duplicated().mean(),
    )
