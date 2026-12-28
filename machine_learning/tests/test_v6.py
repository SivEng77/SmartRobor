import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.v6 import memory
from src.v6.advisor import respond
from src.v6.engine import Profile, Scenario, census, discovery, rank, simulate

P = dict(
    investment_budget=5000, currency="USD", province="Battambang", emergency_reserve=800
)
S = dict(
    profile=P,
    setup=100,
    equipment=200,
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
base = "/api/v6/"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "store", memory.SQLite(str(tmp_path / "v6.db")))
    with TestClient(app, base_url="http://testserver/api/v6/") as c:
        yield c


@pytest.mark.parametrize("province", list(census()))
def test_provinces(province):
    p = Profile(**(P | dict(province=province)))
    r = rank(p)
    assert r["province"] == province and r["recommendations"]
    assert all(
        row["financial"]["total_required"] <= 4200 for row in r["recommendations"]
    )


def test_math():
    f = simulate(Scenario(**S))
    b = f["scenarios"]["base"]
    assert (
        b["operating_profit"] == 300
        and b["cash_flow"][-1] == 7400
        and b["required"] == 1300
    )
    assert f["stress"]["no sales 3 months"] == [3500, 3200, 2900]
    for price in [0, 2]:
        x = simulate(Scenario(**(S | dict(price=price))))["scenarios"]["base"]
        assert x["payback"] == x["break_even_units"] is None
    x = simulate(
        Scenario(
            **(
                S
                | dict(
                    profile=P
                    | dict(premises="own", currency="KHR", emergency_reserve=6000),
                    customers=0,
                )
            )
        )
    )["scenarios"]["base"]
    assert not x["affordable"] and x["fixed"] == 150
    assert not rank(Profile(**(P | dict(currency="KHR"))))["recommendations"]
    assert len(discovery()) >= 50


def test_conversations():
    s = {}
    for m in [
        "ខ្ញុំមានដើមទុន ៥០០០ ដុល្លារ។",
        "ខ្ញុំនៅខេត្តបាត់ដំបង។",
        "ខ្ញុំមានទីតាំងផ្ទាល់ខ្លួន។",
        "ខ្ញុំមិនទាន់មានបទពិសោធន៍ទេ។",
        "ខ្ញុំចង់រកចំណូលបាន ៥០០ ដុល្លារក្នុងមួយខែ។",
    ]:
        respond(s, m)
    p = s["profile"]
    assert (
        p["province"] == "Battambang"
        and p["premises"] == "own"
        and p["experience_years"] == 0
        and p["expected_monthly_income"] == "500"
        and p["investment_budget"] == "5000"
    )
    s = {}
    for m in [
        "I have $3,000 in Siem Reap.",
        "I want to protect $800 as an emergency reserve.",
        "I can only work in the evening.",
        "I prefer an online business.",
    ]:
        r = respond(s, m)
    assert (
        s["profile"]["emergency_reserve"] == "800"
        and s["profile"]["business_type"] == "ONLINE"
        and not r["recommendations"]
    )
    s = {}
    for m in [
        "ខ្ញុំមានដើមទុន ១០០០០ ដុល្លារ។",
        "ខ្ញុំចង់បើកហាងកាហ្វេនៅភ្នំពេញ។",
        "បើខ្ញុំលក់មិនសូវដាច់រយៈពេល ៣ ខែ តើប្រាក់របស់ខ្ញុំអាចគ្រប់គ្រាន់ទេ?",
    ]:
        r = respond(s, m)
    assert "6220" in r["answer"]
    assert (
        len(respond(s, "Compare the first two recommendations.")["recommendations"])
        == 2
    )
    for m in [
        "Change my budget to $8,000.",
        "Change my province to Kampot.",
        "Exclude food businesses.",
        "Find potential suppliers.",
        "Explain everything in Khmer.",
    ]:
        r = respond(s, m)
    assert (
        s["profile"]["language"] == "km"
        and s["profile"]["province"] == "Kampot"
        and "cafe" in s["profile"]["excluded_categories"]
    )
    respond(s, "Forget my financial information.")
    assert "8000" not in str(s)
    respond(s, "Start a new conversation.")
    assert not s


def test_privacy(client):
    c = client
    assert c.put("profile", json=P).is_success
    assert c.put("memory", json={"remember": True}).is_success
    with memory.store.db() as db:
        assert "5000" not in str(db.execute("select * from memory").fetchall())
    assert c.put(
        "memory", json={"remember": True, "financial_consent": True}
    ).is_success
    c.post("financial/simulate", json=S)
    assert c.get("profile", headers={"X-V6-Identity": "fake"}).status_code == 401
    assert (
        "5000"
        not in TestClient(app).get(base + "profile", headers={"X-User-Id": "123"}).text
    )
    c.post("chat", json={"message": "Forget my financial information"})
    with memory.store.db() as db:
        assert "5000" not in str(db.execute("select * from memory").fetchall())
    assert c.put("memory", json={"remember": False}).is_success
    with memory.store.db() as db:
        assert not db.execute("select * from memory").fetchall()


def test_all_routes(client):
    c = client
    calls = {}

    def call(method, path, body=None):
        r = c.request(method, path, json=body)
        assert (
            r.is_success
            and r.headers["x-engine"] == "6.0"
            and r.headers["x-request-id"]
        ), (path, r.text[:200])
        calls[(method, base + path.replace("active", "{id}"))] = r.status_code
        return r

    for k in [
        "feedback/export",
        "health",
        "models/status",
        "profile",
        "business-categories",
        "conversations",
        "conversations/active",
    ]:
        call("get", k)
    call("put", "memory", {"remember": False})
    call("put", "profile", P)
    for k in ["profile/analyze", "profile/completeness"]:
        call("post", k, P)
    for k in ["chat", "chat/stream"]:
        call("post", k, dict(message="Show cheaper businesses"))
    for k in ["financial/analyze", "financial/simulate", "financial/stress-test"]:
        call("post", k, S)
    for k in [
        "risk/analyze",
        "recommend/alternatives",
        "compare",
        "recommend/explain",
        "recommend",
    ]:
        r = call("post", k, {})
    call(
        "post",
        "feedback",
        dict(
            business_id=r.json()["recommendations"][0]["business_id"],
            action="save",
            research_consent=True,
        ),
    )
    assert len(c.get("feedback/export").json()["labels"]) == 1
    call("post", "suppliers", dict(business_id="cafe", keyword="coffee"))
    call("delete", "conversations/active")
    call("delete", "profile")
    assert set(calls) == {
        (m, p)
        for p, methods in app.openapi()["paths"].items()
        if p.startswith(base)
        for m in methods
    }


def test_currency_and_move(client):
    c = client
    c.post("chat", json={"message": "Budget 5000"})
    assert "currency" in c.get("profile").json()["missing"]
    c.post("chat", json={"message": "USD"})
    assert c.get("profile").json()["available_capital"] is None
    assert c.put(
        "profile",
        json=dict(
            province="Phnom Penh",
            latitude=11.5564,
            longitude=104.9282,
            district="test",
            radius_m=500,
        ),
    ).is_success
    c.post("chat", json={"message": "Change my location to Siem Reap."})
    p = c.get("profile").json()["profile"]
    assert p["province"] == "Siem Reap" and not set(p) & {
        "district",
        "latitude",
        "longitude",
        "radius_m",
    }
    c.post("chat", json={"message": "Kampot or Battambang"})
    assert c.get("profile").json()["profile"]["province"] == "Siem Reap"
    c.post("chat", json={"message": "I do not want a restaurant."})
    assert "restaurant" in c.get("profile").json()["profile"]["excluded_categories"]
    assert c.post("recommend", json={"top_n": 8}).status_code == 422
    assert c.put("profile", json={"user_id": "bad"}).status_code == 422


def test_signed_identity(client, monkeypatch):
    import hmac
    import time

    secret = "z" * 40
    monkeypatch.setenv("V6_GATEWAY_SECRET", secret)

    def headers(subject):
        value = subject + "." + str(int(time.time()) + 90)
        return {
            "X-V6-Identity": value
            + "."
            + hmac.digest(secret.encode(), value.encode(), "sha256").hex()
        }

    assert client.put("profile", json=P, headers=headers("alice")).is_success
    assert "5000" in client.get("profile", headers=headers("alice")).text
    assert "5000" not in client.get("profile", headers=headers("bob")).text
    assert "5000" not in client.get("profile").text


def test_reload(client):
    c = client
    c.put("profile", json=P)
    c.put("memory", json={"remember": True})
    memory.sessions.clear()
    p = c.get("profile").json()["profile"]
    assert p["province"] == "Battambang" and "investment_budget" not in p
    c.put("profile", json=P)
    c.put("memory", json={"remember": True, "financial_consent": True})
    memory.sessions.clear()
    assert "5000" in c.get("profile").text
    c.delete("profile")
    memory.sessions.clear()
    assert "5000" not in c.get("profile").text


def test_archive_isolation(client):
    c = client
    c.post("chat", json={"message": "I have $5000"})
    c.post("chat", json={"message": "Start a new conversation"})
    assert "5000" not in c.get("profile").text
    archive = c.get("conversations").json()[1]["id"]
    assert "5000" in c.get("conversations/" + archive).text
    assert TestClient(app).get(base + "conversations/" + archive).status_code == 404
    c.post("chat", json={"message": "Forget my financial information"})
    assert c.get("conversations/" + archive).status_code == 404


def test_supplied_fx():
    # Synthetic unit-test ratio, no market quote.
    p = Profile(
        investment_budget=10000,
        emergency_reserve=1600,
        currency="KHR",
        exchange_rate=dict(
            khr_per_usd=2, source="synthetic test only", observed_on="2025-01-01"
        ),
    )
    r = rank(p)
    assert r["exchange_rate"]["source"] == "synthetic test only"
    assert r["recommendations"][0]["financial"]["available_budget"] == 4200
