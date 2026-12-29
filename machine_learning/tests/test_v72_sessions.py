"""SmartRobor AI V7.2 HTTP Session Memory & End-to-End Reliability Regression Suite.

All 15 mandatory HTTP session tests execute through actual FastAPI endpoints
using fresh TestClient instances (never sharing a raw Python dict and never
pre-initializing via legacy endpoints unless explicitly testing cross-version
interoperability).

Also includes regression tests for additional bugs uncovered during the
independent V7.2 end-to-end audit (BUG-16 through BUG-20):
- BUG-16: V7.2 session memory loss (`sr6` cookie never set on `/api/v7_2/chat`)
- BUG-17: `v66_profile_extras` (`occupation`, `working_capital_months`) dropped on Turn 2
- BUG-18: `new_conversation` leaked `lacked_skills`/`last_nonempty`; `forget_finances` leaked `last_nonempty`
- BUG-19: `/api/v7_2/moc/discover?category=...` returned 0 for sector names and SmartRobor category IDs
- BUG-20: Chat validation error leaked raw Pydantic class name (`ProfileV66`) and docs URL
"""

from __future__ import annotations

import hashlib
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from api.main import app
from src.v6 import memory as v6_memory


@pytest.fixture(autouse=True)
def isolated_v6_session_store(tmp_path, monkeypatch):
    """Isolate in-memory sessions and SQLite persistence per test without touching real data."""
    monkeypatch.setattr(v6_memory, "store", v6_memory.SQLite(tmp_path / "v6_sessions_test.sqlite"))
    v6_memory.sessions.clear()
    yield
    v6_memory.sessions.clear()


def _fresh_client() -> TestClient:
    return TestClient(app)


# ==============================================================================
# TEST 1: Fresh V7.2 conversation without initialization (exact user repro)
# ==============================================================================


def test_01_fresh_v72_conversation_without_legacy_initialization():
    """Exact reproduction: fresh TestClient -> POST /api/v7_2/chat Turn 1 & Turn 2."""
    with _fresh_client() as client:
        r1 = client.post(
            "/api/v7_2/chat",
            json={"message": "I have $5000 in Battambang.", "use_llm": False},
        )
        assert r1.status_code == 200
        assert "sr6" in client.cookies, "Expected sr6 session cookie on fresh /api/v7_2/chat"
        j1 = r1.json()
        assert j1["profile_summary"]["investment_budget"] == 5000.0
        assert j1["profile_summary"]["province"] == "Battambang"
        assert j1["profile_summary"]["currency"] == "USD"

        r2 = client.post(
            "/api/v7_2/chat",
            json={"message": "Reserve $1000 for emergencies.", "use_llm": False},
        )
        assert r2.status_code == 200
        j2 = r2.json()
        ps2 = j2["profile_summary"]
        assert ps2["investment_budget"] == 5000.0
        assert ps2["emergency_reserve"] == 1000.0
        assert ps2["available_capital"] == 4000.0
        assert ps2["province"] == "Battambang"
        assert ps2["currency"] == "USD"
        assert j2["returned_count"] >= 3


# ==============================================================================
# TEST 2: Khmer multi-turn conversation through HTTP
# ==============================================================================


def test_02_khmer_multiturn_conversation_over_http():
    """Full multi-turn Khmer conversation over fresh HTTP /api/v7_2/chat without pre-init."""
    with _fresh_client() as client:
        t1 = client.post(
            "/api/v7_2/chat",
            json={"message": "ខ្ញុំមានលុយ ៥០០០ ដុល្លារ នៅបាត់ដំបង តើគួររកស៊ីអ្វីល្អ?", "use_llm": False},
        )
        assert t1.status_code == 200
        assert "sr6" in client.cookies
        p1 = t1.json()["profile_summary"]
        assert p1["investment_budget"] == 5000.0
        assert p1["province"] == "Battambang"
        assert p1["currency"] == "USD"

        t2 = client.post(
            "/api/v7_2/chat",
            json={"message": "ខ្ញុំចង់ទុកលុយ ១០០០ ដុល្លារសម្រាប់បន្ទាន់", "use_llm": False},
        ).json()
        assert t2["profile_summary"]["investment_budget"] == 5000.0
        assert t2["profile_summary"]["emergency_reserve"] == 1000.0
        assert t2["profile_summary"]["available_capital"] == 4000.0

        t3 = client.post(
            "/api/v7_2/chat",
            json={"message": "សូមណែនាំតែ ៣ មុខបានហើយ", "use_llm": False},
        ).json()
        assert t3["requested_count"] == 3
        assert t3["returned_count"] == 3
        assert t3["profile_summary"]["province"] == "Battambang"

        t4 = client.post(
            "/api/v7_2/chat",
            json={"message": "បើខ្ញុំប្ដូរទៅសៀមរាបវិញ?", "use_llm": False},
        ).json()
        assert t4["profile_summary"]["province"] == "Siem Reap"
        assert t4["profile_summary"]["investment_budget"] == 5000.0
        assert t4["profile_summary"]["emergency_reserve"] == 1000.0

        t5 = client.post(
            "/api/v7_2/chat",
            json={"message": "ខ្ញុំអត់ចេះធ្វើម្ហូបទេ", "use_llm": False},
        ).json()
        assert "cooking" not in t5["profile_summary"]["skills"]
        assert "cooking" in t5["profile_summary"]["lacked_skills"]
        assert "restaurant" in t5["profile_summary"]["excluded_categories"]

        t6 = client.post(
            "/api/v7_2/chat",
            json={"message": "ខ្ញុំមានផ្ទះផ្ទាល់ខ្លួន មិនបាច់ជួលទេ", "use_llm": False},
        ).json()
        assert t6["profile_summary"]["premises"] == "own"
        assert t6["profile_summary"]["available_capital"] == 4000.0

        t7 = client.post(
            "/api/v7_2/chat",
            json={"message": "ជួយធ្វើផែនការអាជីវកម្មឱ្យខ្ញុំមួយ", "use_llm": False},
        ).json()
        assert t7["primary_intent"] == "create_business_plan"
        assert t7["business_plan_handoff"]["province"] == "Siem Reap"
        assert t7["business_plan_handoff"]["investment_budget"] == 5000.0


# ==============================================================================
# TEST 3: English multi-turn conversation through HTTP
# ==============================================================================


def test_03_english_multiturn_conversation_over_http():
    with _fresh_client() as client:
        r1 = client.post(
            "/api/v7_2/chat",
            json={"message": "I am a student with $5000 in Battambang.", "use_llm": False},
        ).json()
        assert r1["profile_summary"]["investment_budget"] == 5000.0
        assert r1["profile_summary"]["province"] == "Battambang"

        r2 = client.post(
            "/api/v7_2/chat",
            json={"message": "Reserve $1000 for emergencies.", "use_llm": False},
        ).json()
        assert r2["profile_summary"]["investment_budget"] == 5000.0
        assert r2["profile_summary"]["emergency_reserve"] == 1000.0
        assert r2["profile_summary"]["available_capital"] == 4000.0

        # Verify BUG-17: occupation='student' in v66_profile_extras survived Turn 2!
        tok = client.cookies.get("sr6")
        assert tok is not None
        key = hashlib.sha256(tok.encode()).hexdigest()
        assert v6_memory.sessions[key][1].get("v66_profile_extras", {}).get("occupation") == "student"

        r3 = client.post(
            "/api/v7_2/chat",
            json={"message": "Recommend top 3 businesses.", "use_llm": False},
        ).json()
        assert r3["requested_count"] == 3
        assert r3["returned_count"] == 3

        r4 = client.post(
            "/api/v7_2/chat",
            json={"message": "Compare #1 and #3.", "use_llm": False},
        ).json()
        assert r4["primary_intent"] == "compare"
        assert r4["compare_indices"] == [1, 3]
        assert r4["returned_count"] == 2
        assert [x["business_id"] for x in r4["recommendations"]] == [
            r3["recommendations"][0]["business_id"],
            r3["recommendations"][2]["business_id"],
        ]


# ==============================================================================
# TEST 4: Budget and reserve preservation (including invalid update rejection)
# ==============================================================================


def test_04_budget_and_reserve_preservation_and_clean_validation_error():
    with _fresh_client() as client:
        client.post("/api/v7_2/chat", json={"message": "I have $5000 in Battambang.", "use_llm": False})
        t2 = client.post("/api/v7_2/chat", json={"message": "Reserve $1000 for emergencies.", "use_llm": False}).json()
        assert t2["profile_summary"]["available_capital"] == 4000.0

        # Attempt invalid reserve > budget: must return clean user error without Pydantic traceback (BUG-20)
        bad = client.post("/api/v7_2/chat", json={"message": "Reserve $6000 for emergencies.", "use_llm": False}).json()
        assert bad.get("validation_error") is True
        assert "ProfileV66" not in bad["answer"]
        assert "errors.pydantic.dev" not in bad["answer"]

        # Valid budget & reserve from prior turn must remain intact
        t3 = client.post("/api/v7_2/chat", json={"message": "I have my own shop.", "use_llm": False}).json()
        assert t3["profile_summary"]["investment_budget"] == 5000.0
        assert t3["profile_summary"]["emergency_reserve"] == 1000.0
        assert t3["profile_summary"]["available_capital"] == 4000.0
        assert t3["profile_summary"]["premises"] == "own"


# ==============================================================================
# TEST 5: Province changes over HTTP
# ==============================================================================


def test_05_province_changes_preserve_finances_and_clear_stale_geo():
    with _fresh_client() as client:
        r1 = client.post(
            "/api/v7_2/chat",
            json={"message": "I have $5000 with $1000 reserve in Phnom Penh.", "use_llm": False},
        ).json()
        assert r1["profile_summary"]["province"] == "Phnom Penh"

        # Seed stale district/lat/lon via session state to ensure province switch clears them
        tok = client.cookies.get("sr6")
        assert tok is not None
        key = hashlib.sha256(tok.encode()).hexdigest()
        v6_memory.sessions[key][1]["profile"].update(
            {"district": "Chamkar Mon", "latitude": 11.5564, "longitude": 104.9282}
        )

        r2 = client.post(
            "/api/v7_2/chat",
            json={"message": "What if I move to Mondul Kiri instead?", "use_llm": False},
        ).json()
        assert r2["profile_summary"]["province"] == "Mondul Kiri"
        assert r2["profile_summary"]["investment_budget"] == 5000.0
        assert r2["profile_summary"]["emergency_reserve"] == 1000.0
        assert r2["profile_summary"]["available_capital"] == 4000.0

        saved_prof = v6_memory.sessions[key][1]["profile"]
        assert "district" not in saved_prof
        assert "latitude" not in saved_prof
        assert "longitude" not in saved_prof


# ==============================================================================
# TEST 6: Monthly income must not overwrite budget (English & Khmer)
# ==============================================================================


def test_06_monthly_income_does_not_overwrite_budget_over_http():
    with _fresh_client() as client:
        client.post("/api/v7_2/chat", json={"message": "I have $5000 in Battambang.", "use_llm": False})
        client.post("/api/v7_2/chat", json={"message": "Reserve $1000 for emergencies.", "use_llm": False})

        en_inc = client.post(
            "/api/v7_2/chat",
            json={"message": "I want $500 monthly income.", "use_llm": False},
        ).json()
        assert en_inc["profile_summary"]["investment_budget"] == 5000.0
        assert en_inc["profile_summary"]["emergency_reserve"] == 1000.0
        assert en_inc["profile_summary"]["available_capital"] == 4000.0
        assert en_inc["profile_summary"]["expected_monthly_income"] == 500.0

        km_inc = client.post(
            "/api/v7_2/chat",
            json={"message": "ខ្ញុំចង់បានចំណូល ៨០០ ដុល្លារក្នុងមួយខែ", "use_llm": False},
        ).json()
        assert km_inc["profile_summary"]["investment_budget"] == 5000.0
        assert km_inc["profile_summary"]["expected_monthly_income"] == 800.0


# ==============================================================================
# TEST 7: New conversation reset (BUG-18 regression)
# ==============================================================================


def test_07_new_conversation_resets_profile_and_lacked_skills_and_cache():
    with _fresh_client() as client:
        client.post(
            "/api/v7_2/chat",
            json={"message": "I am a student with $5000 in Battambang. I don't know how to cook.", "use_llm": False},
        )
        reset = client.post(
            "/api/v7_2/chat",
            json={"message": "New conversation", "use_llm": False},
        )
        assert reset.status_code == 200
        assert "new conversation" in reset.json()["answer"].lower()

        after = client.post("/api/v7_2/chat", json={"message": "Hello", "use_llm": False}).json()
        ps = after["profile_summary"]
        assert ps["investment_budget"] is None
        assert ps["province"] is None
        assert ps["lacked_skills"] == []
        assert ps["excluded_categories"] == []

        tok = client.cookies.get("sr6")
        assert tok is not None
        key = hashlib.sha256(tok.encode()).hexdigest()
        st = v6_memory.sessions[key][1]
        assert not st.get("last_nonempty")
        assert not st.get("v66_profile_extras", {}).get("occupation")


# ==============================================================================
# TEST 8: Two independent browser sessions
# ==============================================================================


def test_08_two_independent_browser_sessions():
    with _fresh_client() as browser_a, _fresh_client() as browser_b:
        a1 = browser_a.post(
            "/api/v7_2/chat",
            json={"message": "I have $8000 in Siem Reap.", "use_llm": False},
        ).json()
        b1 = browser_b.post(
            "/api/v7_2/chat",
            json={"message": "I have $4000 in Kampot.", "use_llm": False},
        ).json()
        assert browser_a.cookies.get("sr6") is not None
        assert browser_b.cookies.get("sr6") is not None
        assert browser_a.cookies.get("sr6") != browser_b.cookies.get("sr6")
        assert a1["profile_summary"]["province"] == "Siem Reap"
        assert b1["profile_summary"]["province"] == "Kampot"

        a2 = browser_a.post(
            "/api/v7_2/chat",
            json={"message": "Reserve $2000 for emergencies.", "use_llm": False},
        ).json()
        b2 = browser_b.post(
            "/api/v7_2/chat",
            json={"message": "Reserve $500 for emergencies.", "use_llm": False},
        ).json()
        assert a2["profile_summary"]["investment_budget"] == 8000.0
        assert a2["profile_summary"]["available_capital"] == 6000.0
        assert a2["profile_summary"]["province"] == "Siem Reap"
        assert b2["profile_summary"]["investment_budget"] == 4000.0
        assert b2["profile_summary"]["available_capital"] == 3500.0
        assert b2["profile_summary"]["province"] == "Kampot"


# ==============================================================================
# TEST 9: Concurrent user session isolation
# ==============================================================================


def test_09_concurrent_user_session_isolation():
    profiles = [
        (5000, 1000, "Battambang"),
        (8000, 1500, "Siem Reap"),
        (12000, 2000, "Phnom Penh"),
        (6500, 500, "Kampot"),
        (9000, 1000, "Kandal"),
        (7500, 1500, "Takeo"),
        (15000, 3000, "Preah Sihanouk"),
        (4500, 500, "Kep"),
    ]

    def run_user(spec):
        budget, reserve, prov = spec
        with _fresh_client() as c:
            r1 = c.post(
                "/api/v7_2/chat",
                json={"message": f"I have ${budget} in {prov}.", "use_llm": False},
            )
            assert r1.status_code == 200
            r2 = c.post(
                "/api/v7_2/chat",
                json={"message": f"Reserve ${reserve} for emergencies.", "use_llm": False},
            )
            assert r2.status_code == 200
            ps = r2.json()["profile_summary"]
            return (
                c.cookies.get("sr6"),
                ps["investment_budget"],
                ps["emergency_reserve"],
                ps["available_capital"],
                ps["province"],
            )

    with ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(run_user, profiles))

    tokens = [r[0] for r in results]
    assert all(t is not None and len(t) == 64 for t in tokens)
    assert len(set(tokens)) == len(profiles)
    for (budget, reserve, prov), (_, got_b, got_r, got_a, got_p) in zip(profiles, results):
        assert got_b == float(budget)
        assert got_r == float(reserve)
        assert got_a == float(budget - reserve)
        assert got_p == prov


def test_09b_concurrent_same_session_and_sqlite_wal_across_event_loops():
    """BUG-21 regression: multiple threads/event loops contending on the SAME lock bucket + SQLite writes must never deadlock."""
    shared_token = "a" * 64

    def hammer(worker_id: int):
        with _fresh_client() as c:
            c.cookies.set("sr6", shared_token)
            # Enable remember=True so every request writes to SQLite under concurrency too
            r_mem = c.put("/api/v6/memory", json={"remember": True, "financial_consent": True})
            assert r_mem.status_code == 200
            for step in range(5):
                r = c.put(
                    "/api/v6/profile",
                    json={"investment_budget": 5000 + worker_id * 10 + step, "currency": "USD"},
                )
                assert r.status_code == 200
        return worker_id

    with ThreadPoolExecutor(max_workers=6) as ex:
        done = list(ex.map(hammer, range(6)))
    assert done == list(range(6))


# ==============================================================================
# TEST 10: Cookie creation, security attributes, and propagation
# ==============================================================================


def test_10_cookie_creation_attributes_and_invalid_cookie_rejection():
    with _fresh_client() as client:
        r1 = client.post(
            "/api/v7_2/chat",
            json={"message": "I have $5000 in Battambang.", "use_llm": False},
        )
        set_cookie = r1.headers.get("set-cookie", "")
        assert set_cookie.startswith("sr6="), f"Missing sr6 Set-Cookie header: {set_cookie!r}"
        assert "httponly" in set_cookie.lower()
        assert "samesite=strict" in set_cookie.lower()
        assert "path=/api" in set_cookie.lower()
        assert "max-age=" not in set_cookie.lower(), "Ephemeral session must not set Max-Age before remember=True"

        tok = client.cookies.get("sr6")
        assert tok is not None and len(tok) == 64
        assert all(ch in "0123456789abcdef" for ch in tok)

        # Opt-in persistent memory via PUT /api/v6/memory sets Max-Age=2592000
        r_mem = client.put("/api/v6/memory", json={"remember": True, "financial_consent": False})
        assert r_mem.status_code == 200
        sc_mem = r_mem.headers.get("set-cookie", "")
        assert "max-age=2592000" in sc_mem.lower()

        # Subsequent V7.2 turn preserves token and remembers profile
        r2 = client.post(
            "/api/v7_2/chat",
            json={"message": "Reserve $1000 for emergencies.", "use_llm": False},
        )
        assert r2.status_code == 200
        assert client.cookies.get("sr6") == tok
        assert r2.json()["profile_summary"]["available_capital"] == 4000.0

    # Forged / malformed sr6 cookie must be rejected with HTTP 401
    with _fresh_client() as bad_client:
        bad_client.cookies.set("sr6", "not-a-valid-64-hex-token")
        r_bad = bad_client.post(
            "/api/v7_2/chat",
            json={"message": "Hello", "use_llm": False},
        )
        assert r_bad.status_code == 401


# ==============================================================================
# TEST 11: Session expiration
# ==============================================================================


def test_11_session_expiration_clears_ephemeral_and_respects_consent():
    # Ephemeral session (remember=False): expiry clears everything
    with _fresh_client() as client:
        client.post("/api/v7_2/chat", json={"message": "I have $5000 in Battambang.", "use_llm": False})
        tok = client.cookies.get("sr6")
        assert tok is not None
        key = hashlib.sha256(tok.encode()).hexdigest()
        # Force expiry in the past
        v6_memory.sessions[key] = (time.time() - 10, v6_memory.sessions[key][1])

        after_exp = client.post(
            "/api/v7_2/chat",
            json={"message": "Reserve $1000 for emergencies.", "use_llm": False},
        ).json()
        assert after_exp["profile_summary"]["investment_budget"] is None
        assert after_exp["profile_summary"]["province"] is None
        assert after_exp["profile_summary"]["emergency_reserve"] == 1000.0

    # Consented non-financial persistence (remember=True, financial_consent=False):
    # after expiry, province reloads from SQLite, while budget/reserve are NOT persisted!
    with _fresh_client() as client2:
        client2.post("/api/v7_2/chat", json={"message": "I have $5000 in Kampot.", "use_llm": False})
        client2.put("/api/v6/memory", json={"remember": True, "financial_consent": False})
        tok2 = client2.cookies.get("sr6")
        assert tok2 is not None
        key2 = hashlib.sha256(tok2.encode()).hexdigest()
        v6_memory.sessions[key2] = (time.time() - 10, v6_memory.sessions[key2][1])

        after_exp2 = client2.post("/api/v7_2/chat", json={"message": "Hello", "use_llm": False}).json()
        assert after_exp2["profile_summary"]["province"] == "Kampot"
        assert after_exp2["profile_summary"]["investment_budget"] is None


# ==============================================================================
# TEST 12: Financial information deletion
# ==============================================================================


def test_12_financial_information_deletion_preserves_location_and_clears_cache():
    with _fresh_client() as client:
        client.post(
            "/api/v7_2/chat",
            json={"message": "I have $5000 with $1000 reserve in Battambang.", "use_llm": False},
        )
        fg = client.post(
            "/api/v7_2/chat",
            json={"message": "Forget my financial information.", "use_llm": False},
        )
        assert fg.status_code == 200
        assert "removed" in fg.json()["answer"].lower()

        check = client.post("/api/v7_2/chat", json={"message": "Hello", "use_llm": False}).json()
        ps = check["profile_summary"]
        assert ps["investment_budget"] is None
        assert ps["emergency_reserve"] == 0.0
        assert ps["available_capital"] is None
        assert ps["currency"] is None
        assert ps["province"] == "Battambang"

        # BUG-18: stale last_nonempty must also be cleared so compare cannot resurrect old financial cards
        cmp_after = client.post(
            "/api/v7_2/chat",
            json={"message": "Compare #1 and #2.", "use_llm": False},
        ).json()
        assert cmp_after["returned_count"] == 0


# ==============================================================================
# TEST 13: Browser refresh within the same session
# ==============================================================================


def test_13_browser_refresh_within_same_session_restores_state():
    # Tab load 1
    with _fresh_client() as tab1:
        r1 = tab1.post(
            "/api/v7_2/chat",
            json={"message": "I have $5000 in Battambang.", "use_llm": False},
        )
        assert r1.status_code == 200
        sr6_cookie = tab1.cookies.get("sr6")
        assert sr6_cookie is not None

    # Simulated full browser refresh: brand-new client instance carrying ONLY the sr6 cookie
    with _fresh_client() as tab_after_refresh:
        tab_after_refresh.cookies.set("sr6", sr6_cookie)
        prof = tab_after_refresh.get("/api/v6/profile")
        assert prof.status_code == 200
        assert float(prof.json()["profile"]["investment_budget"]) == 5000.0
        assert prof.json()["profile"]["province"] == "Battambang"

        r2 = tab_after_refresh.post(
            "/api/v7_2/chat",
            json={"message": "Reserve $1000 for emergencies.", "use_llm": False},
        ).json()
        assert r2["profile_summary"]["investment_budget"] == 5000.0
        assert r2["profile_summary"]["emergency_reserve"] == 1000.0
        assert r2["profile_summary"]["available_capital"] == 4000.0
        assert r2["profile_summary"]["province"] == "Battambang"


# ==============================================================================
# TEST 14: No cross-user data leakage
# ==============================================================================


def test_14_no_cross_user_data_leakage_across_all_endpoints():
    with _fresh_client() as user_a, _fresh_client() as user_b:
        user_a.post(
            "/api/v7_2/chat",
            json={
                "message": "I have $9500 with $1500 reserve in Kampot. I know computer repair and don't want food.",
                "use_llm": False,
            },
        )

        # User B asks generic questions and checks profile/conversations endpoints
        b_chat = user_b.post(
            "/api/v7_2/chat",
            json={"message": "Compare #1 and #2.", "use_llm": False},
        ).json()
        assert b_chat["profile_summary"]["investment_budget"] is None
        assert b_chat["profile_summary"]["province"] is None
        assert b_chat["profile_summary"]["skills"] == []
        assert b_chat["profile_summary"]["excluded_categories"] == []
        assert b_chat["returned_count"] == 0

        b_prof = user_b.get("/api/v6/profile").json()
        assert b_prof["profile"].get("investment_budget") is None
        assert b_prof["profile"].get("province") is None

        b_conv = user_b.get("/api/v6/conversations/active").json()
        assert all("Kampot" not in str(h) and "9500" not in str(h) for h in b_conv.get("history", []))


# ==============================================================================
# TEST 15: Validate all other versions using the same session dependency
# ==============================================================================


@pytest.mark.parametrize(
    "version_name,path,payload_extra",
    [
        ("v6_chat", "/api/v6/chat", {}),
        ("v6_5_chat", "/api/v6_5/chat", {}),
        ("v6_6_chat", "/api/v6_6/chat", {"use_llm": False}),
        ("v7_2_chat", "/api/v7_2/chat", {"use_llm": False}),
    ],
)
def test_15_all_versions_using_session_dependency_propagate_cookie_and_memory(version_name, path, payload_extra):
    with _fresh_client() as client:
        r1 = client.post(path, json={"message": "I have $5000 in Battambang."} | payload_extra)
        assert r1.status_code == 200, f"{version_name} turn 1 failed"
        assert "sr6" in client.cookies, f"{version_name} did not set sr6 cookie on fresh client"
        tok = client.cookies.get("sr6")

        r2 = client.post(path, json={"message": "Reserve $1000 for emergencies."} | payload_extra)
        assert r2.status_code == 200, f"{version_name} turn 2 failed"
        assert client.cookies.get("sr6") == tok

        # Verify persisted session state has both budget=5000 and reserve=1000 in Battambang
        prof = client.get("/api/v6/profile").json()["profile"]
        assert float(prof["investment_budget"]) == 5000.0, f"{version_name} lost investment_budget"
        assert float(prof["emergency_reserve"]) == 1000.0, f"{version_name} lost emergency_reserve"
        assert prof["province"] == "Battambang", f"{version_name} lost province"


@pytest.mark.parametrize(
    "stream_path,payload_extra",
    [
        ("/api/v6/chat/stream", {}),
        ("/api/v6_5/chat/stream", {}),
        ("/api/v6_6/chat/stream", {"use_llm": False}),
        ("/api/v7_2/chat/stream", {"use_llm": False}),
    ],
)
def test_15b_all_streaming_chat_endpoints_propagate_cookie_on_fresh_client(stream_path, payload_extra):
    with _fresh_client() as client:
        r1 = client.post(stream_path, json={"message": "I have $5000 in Battambang."} | payload_extra)
        assert r1.status_code == 200
        assert "sr6" in client.cookies, f"{stream_path} missing sr6 cookie on fresh client"
        assert "event: result" in r1.text

        prof = client.get("/api/v6/profile").json()["profile"]
        assert float(prof["investment_budget"]) == 5000.0
        assert prof["province"] == "Battambang"


# ==============================================================================
# BUG-19 REGRESSION: /api/v7_2/moc/discover category filtering
# ==============================================================================


def test_bug19_moc_discover_supports_sector_names_and_smartrobor_categories():
    with _fresh_client() as client:
        r_sector = client.get("/api/v7_2/moc/discover", params={"category": "Food and beverage", "size": 5})
        assert r_sector.status_code == 200
        js = r_sector.json()
        assert js["total"] > 0
        assert js["gps_fabricated"] is False
        assert all(item["has_gps"] is False and item["latitude"] is None for item in js["items"])

        r_cafe = client.get("/api/v7_2/moc/discover", params={"category": "cafe", "size": 5})
        assert r_cafe.status_code == 200
        assert r_cafe.json()["total"] > 0

        r_code = client.get("/api/v7_2/moc/discover", params={"category": "561", "size": 5})
        assert r_code.status_code == 200
        assert r_code.json()["total"] > 0
