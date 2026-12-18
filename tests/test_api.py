import json
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

import api


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SQLITE_FILE", str(tmp_path / "test.sqlite"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("REDIS_URL", raising=False)
    with TestClient(api.app, base_url="http://localhost") as c:
        yield c


def test_add_and_rollback(client):
    n = len(client.get("/api/deals").json()["deals"])
    row = {**api.DEMO[0], "name": str(uuid4())}
    assert client.post("/api/deals", json=[row, api.DEMO[0]]).status_code == 409
    assert len(client.get("/api/deals").json()["deals"]) == n
    assert client.post("/api/deals", json=[row]).status_code == 201
    assert client.post("/api/deals", json=[{**row, "fcf": 100}]).status_code == 422
    assert (
        client.post("/api/search", json={"text": "diesel"}).json()[0]
        == "Northline Freight"
    )


def test_extraction(client, monkeypatch):
    import anthropic

    row = api.DEMO[0]
    url = "/api/extract"
    assert client.post(url, json={"text": "abc"}).status_code == 503
    monkeypatch.setenv("ANTHROPIC_API_KEY", "mock")
    monkeypatch.setenv("CLAUDE_MODEL", "mock")

    def fake(**kw):
        return SimpleNamespace(content=[SimpleNamespace(text=json.dumps(row))])

    monkeypatch.setattr(
        anthropic,
        "Anthropic",
        lambda **kw: SimpleNamespace(messages=SimpleNamespace(create=fake)),
    )
    assert client.post(url, json={"text": row["note"]}).json()["deal"] == row
    assert client.post(url, json={"text": "No matching quote"}).status_code == 422
    assert (
        client.post(
            url, json={"text": "abc"}, headers={"Sec-Fetch-Site": "cross-site"}
        ).status_code
        == 403
    )


def test_batch_screen():
    from screen import screen

    frame = screen(api.ROOT / "examples/targets.csv")
    assert len(frame) == 2
    assert frame.gap_pct.is_monotonic_decreasing


def test_local_boundary(client):
    response = client.get("/api/deals")
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"
    assert client.get("/api/deals", headers={"host": "example.org"}).status_code == 400
    assert (
        client.post(
            "/api/search",
            json={"text": "abc"},
            headers={"origin": "http://localhost:5000"},
        ).status_code
        == 403
    )
    assert client.post("/api/search", json={"text": "x" * 1048576}).status_code == 413
