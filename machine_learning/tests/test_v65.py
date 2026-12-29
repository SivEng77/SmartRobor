import base64
import io
import secrets
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.v6.engine import Profile
from src.v6_5 import bench, data, knowledge, planning

API = "/api/v6_5/"
P = dict(
    investment_budget=6000,
    emergency_reserve=800,
    currency="USD",
    province="Kampot",
    preferred_categories=["ហាងកាហ្វេ"],
)
S = dict(
    business_type="new business",
    profile=P,
    setup=250,
    equipment=100,
    inventory=100,
    rent=150,
    salary=100,
    electricity=50,
    transportation=0,
    marketing=0,
    other=0,
    price=5,
    product_cost=2,
    customers=10,
    days=20,
    tax_interest=0,
)
row = dict(category="cafe", province="Kampot", currency="USD", consent=True)


def upload(text):
    return {"content": base64.b64encode(text.encode()).decode(), "format": "csv"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    token = secrets.token_hex(32)
    monkeypatch.setenv("V65_SURVEY_DB", str(tmp_path / "research.db"))
    monkeypatch.setenv("SMARTROBOR_RESEARCH_TOKEN", token)
    with TestClient(
        app, base_url="http://testserver" + API, headers={"X-Research-Token": token}
    ) as c:
        yield c


@pytest.mark.parametrize(
    "path",
    [
        "admin/survey/responses",
        "admin/survey/export",
        "admin/history",
        "admin/categories",
        "admin/models/benchmark",
        "admin/survey/review",
        "admin/categories/review",
        "datasets/import/preview",
        "datasets/import/confirm",
        "knowledge/feedback",
    ],
)
def test_role(client, path):
    r = client.request(
        "GET"
        if path
        in [
            "admin/survey/responses",
            "admin/survey/export",
            "admin/history",
            "admin/categories",
        ]
        else "POST",
        path,
        headers={"X-Research-Token": "invalid"},
        json={},
    )
    assert r.status_code == 403


@pytest.mark.parametrize(
    "delta",
    [
        {"consent": False},
        {"consent": "false"},
        {"employees": -1},
        {"days": 32},
        {"monthly_sales": -1},
        {"currency": None, "rent": 10},
        {"district": " =SUM(A1)"},
        {"category": "fake"},
        {"province": "Unknown"},
        {"closure_date": "2024-01-01"},
        {"challenges": "@x"},
        {"name": "personal"},
    ],
)
def test_validation(client, delta):
    assert client.post("survey", json=row | delta).status_code == 422
    assert client.get("admin/survey/responses").json()["total"] == 0


def test_permissions_and_corrections(client):
    data = row | dict(reported_profit=-10, district="private")
    a, b = [client.post("survey", json=data).json() for _ in range(2)]
    assert a["id"] != b["id"]
    assert "duplicate_review" in client.get("admin/survey/responses").text
    assert "private" not in client.get("datasets/coverage").text
    assert "cafe" not in client.get("admin/survey/export").text
    client.post("admin/survey/review", json=dict(id=a["id"], status="approved"))
    raw = client.get("admin/survey/export").text
    assert "USER_PROVIDED" in raw and "private" not in raw and "VERIFIED" not in raw
    assert (
        client.post(
            "survey/change",
            json=dict(id=a["id"], receipt=b["receipt"], action="withdraw"),
        ).status_code
        == 404
    )
    assert client.post(
        "survey/change",
        json=dict(id=a["id"], receipt=a["receipt"], action="correct", replacement=row),
    ).is_success
    assert "cafe" not in client.get("admin/survey/export").text
    assert client.post(
        "survey/change", json=dict(id=a["id"], receipt=a["receipt"], action="withdraw")
    ).is_success
    assert client.get("admin/survey/responses").json()["total"] == 1


def test_excel_preview(client):
    from xml.etree.ElementTree import SubElement, tostring

    from defusedxml import ElementTree as xml

    raw = Path("datasets/templates/business_survey_v6_5.xlsx").read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        key = "xl/worksheets/sheet2.xml"
        t = xml.fromstring(z.read(key))
        ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
        sheet = t.find(ns + "sheetData")
        for child in list(sheet)[1:]:
            sheet.remove(child)
        r = SubElement(sheet, ns + "row", r="2")
        for col, x in [("A", "cafe"), ("B", "Kampot"), ("AL", "TRUE")]:
            cell = SubElement(r, ns + "c", r=col + "2", t="inlineStr")
            SubElement(SubElement(cell, ns + "is"), ns + "t").text = x
        for formula in (False, True):
            if formula:
                SubElement(cell, ns + "f").text = "1+1"
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as w:
                for name in z.namelist():
                    w.writestr(name, tostring(t) if name == key else z.read(name))
            res = client.post(
                "datasets/import/preview",
                json=dict(
                    format="xlsx", content=base64.b64encode(buf.getvalue()).decode()
                ),
            )
            assert res.status_code == (422 if formula else 200), res.text[:100]


def test_request_size(client):
    assert client.post("survey", content=b" " * 65537).status_code == 413
    assert (
        client.post(
            "datasets/import/preview",
            json=upload("category,province,consent\ncafe,=bad,true"),
        ).status_code
        == 422
    )


def test_province_change(client):
    client.post("chat", json={"message": "ខ្ញុំមានដើមទុន ៥០០០ ដុល្លារ នៅខេត្តបាត់ដំបង"})
    assert "Battambang" in client.get("http://testserver/api/v6/profile").text
    assert (
        client.post("chat", json={"message": "Change to Siem Reap"}).json()["province"]
        == "Siem Reap"
    )


def test_preference():
    assert planning.canonical("ហាងកាហ្វេ") == "cafe"
    p = Profile(**P)
    r = planning.recommend(planning.Choice(profile=p))
    assert r["recommendations"][0]["business_id"] == "cafe"
    assert not planning.recommend(
        planning.Choice(profile=Profile(**(P | dict(investment_budget=500))))
    )["recommendations"]
    assert (
        "bakery"
        in planning.recommend(
            planning.Choice(
                profile=Profile(**(P | dict(preferred_categories=["bakery"])))
            )
        )["excluded"]
    )


@pytest.mark.parametrize(
    "delta",
    [
        dict(customers=0),
        dict(product_cost=5),
        dict(product_cost=8),
        dict(price=0),
        dict(profile=P | dict(premises="own", currency="KHR")),
        dict(profile=P | dict(emergency_reserve=6200)),
    ],
)
def test_stress(delta):
    x = planning.seasonal(
        planning.Seasonal(**(S | delta), volume_factors=[0] * 3 + [1] * 9)
    )
    b = x["scenarios"]["base"]
    assert b["seasonal_closing_cash"][2] == b["cash"] - 3 * b["fixed"]
    if b["operating_profit"] <= 0:
        assert b["payback"] is None
    if b["contribution_margin"] is None or b["contribution_margin"] <= 0:
        assert b["break_even_revenue"] is None
    if "profile" in delta and delta["profile"].get("premises") == "own":
        assert b["fixed"] == 150


def test_data():
    assert data.province("Siemreap") == "Siem Reap"
    assert (
        len(data.load_local(data.DATA / "business_financial_observations.csv")) == 1759
    )
    assert len(data.load_local(data.DATA / "taxonomy.json")) == 115
    assert (
        len(data.load_local(data.ROOT / "datasets/v4/directory.sqlite", "provinces"))
        >= 25
    )
    assert data.load_local(
        data.ROOT / "datasets/templates/business_survey_v6_5.xlsx", "Responses"
    ).empty


def test_fallback(client, monkeypatch):
    def offline(*a, **k):
        raise OSError()

    monkeypatch.setattr(knowledge, "vector", offline)
    assert (
        client.post("knowledge/search", json=dict(query="working capital")).json()[
            "provider"
        ]
        == "bm25"
    )
    assert (
        client.post(
            "knowledge/search", json=dict(query="working capital", mode="vector")
        ).status_code
        == 422
    )
    monkeypatch.setattr(bench, "available", lambda: dict(online=True, models=["test"]))
    monkeypatch.setattr(bench, "probe", offline)
    assert (
        client.post(
            "admin/models/benchmark", json=dict(question_id="0-km", model="test")
        ).status_code
        == 503
    )
    assert client.post("chat", json=dict(message="5000 USD")).is_success


def test_endpoints(client, monkeypatch):
    paths = set()

    def call(path, d=None):
        r = client.get(path) if d is None else client.post(path, json=d)
        assert (
            r.is_success
            and r.headers.get("X-Request-ID")
            and r.headers["X-Engine"] == "6.5"
        ), (path, r.text[:140])
        paths.add((path, "get" if d is None else "post"))
        return r

    for k in "health datasets datasets/sources datasets/quality system/status datasets/coverage categories categories/financial-coverage survey/schema admin/survey/responses admin/survey/export admin/history admin/categories models/availability models models/evaluation".split():
        call(k)
    for k in ["recommend", "recommend/explain", "personalized"]:
        call(k, dict(profile=P))
    for k in ["chat", "chat/stream"]:
        call(k, dict(message="Show me cheaper businesses"))
    for k in ["financial/simulate", "financial/estimate"]:
        call(k, S)
    rec = call("survey", row).json()
    call("admin/survey/review", dict(id=rec["id"], status="approved"))
    call("survey/change", dict(id=rec["id"], receipt=rec["receipt"], action="withdraw"))
    batch = upload("category,province,consent\ncafe,Kampot,true")
    ticket = call("datasets/import/preview", batch).json()["preview_id"]
    assert (
        client.post(
            "datasets/import/confirm",
            json=upload("category,province,consent\ncafe,Kep,true")
            | dict(preview_id=ticket),
        ).status_code
        == 409
    )
    call("datasets/import/confirm", batch | dict(preview_id=ticket))
    assert (
        client.post(
            "datasets/import/confirm", json=batch | dict(preview_id=ticket)
        ).status_code
        == 409
    )
    call(
        "admin/categories/review", dict(code="563", decision="accept", category="cafe")
    )
    doc = call("knowledge/search", dict(query="working capital", mode="bm25")).json()[
        "items"
    ][0]
    call(
        "knowledge/feedback",
        dict(query="working capital", document_id=doc["id"], relevant=True),
    )
    monkeypatch.setattr(bench, "available", lambda: dict(online=True, models=["test"]))
    monkeypatch.setattr(bench, "probe", lambda *args: dict(mock=True))
    call("admin/models/benchmark", dict(question_id="0-en", model="test"))
    assert paths == {
        (p[len(API) :], m)
        for p, d in app.openapi()["paths"].items()
        if p.startswith(API)
        for m in d
    }
