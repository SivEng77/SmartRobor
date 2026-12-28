"""Dashboard HTTP contract and security boundaries."""

from fastapi.testclient import TestClient
from api.main import app
from api.dashboard import FILES

client = TestClient(app)


def test_shell_and_dependencies():
    for path in FILES:
        r = client.get(path)
        assert r.status_code == 200
        assert "default-src 'self'" in r.headers["content-security-policy"]
    assert client.get("/docs").status_code == 200
    assert "/ui" not in client.get("/openapi.json").json()["paths"]
    assert client.get("/ui-static/README.md").status_code == 404


def test_reference_data():
    rows = client.get("/ui-data/research").json()
    assert len(rows) == 4 and all(
        set(row) == {"name", "random", "city"} for row in rows
    )
    assert all(0 <= row["city"] <= 1 and 0 <= row["random"] <= 1 for row in rows)
    assert (
        len(client.get("/ui-data/map").json())
        == client.get("/api/v2/health").json()["provinces"]
    )


def test_dashboard_auth(monkeypatch):
    monkeypatch.setenv("SMARTROBOR_TOKEN", "ui-test-secret")
    for path in FILES:
        r = client.get(path)
        assert r.status_code == 200 and b"ui-test-secret" not in r.content
    for path in (
        "/api/v2/health",
        "/ui-data/map",
        "/ui-data/research",
        "/docs",
        "/openapi.json",
        "/health",
    ):
        assert client.get(path).status_code == 401
        assert (
            client.get(
                path, headers={"Authorization": "Bearer ui-test-secret"}
            ).status_code
            == 200
        )
    assert client.post("/api/v2/recommend", json={}).status_code == 401
