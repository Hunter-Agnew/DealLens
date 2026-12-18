from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

import api


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SQLITE_FILE", str(tmp_path / "test.sqlite"))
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


def test_extraction(client):
    url = "/api/extract"
    text = (api.ROOT / "examples/statement.txt").read_text()
    row = client.post(url, json={"text": text}).json()["deal"]
    assert row["name"] == "Aspen Devices" and row["fcf"] == 6 and row["ask"] == 72
    assert not any(
        d["name"] == row["name"] for d in client.get("/api/deals").json()["deals"]
    )
    for bad in [
        "",
        text.replace("USD millions", "EUR millions"),
        text.replace("Unlevered", "Levered"),
        text.replace("Revenue 42.", "Revenue 42. Revenue 80."),
        text.replace("11%", "11"),
    ]:
        assert client.post(url, json={"text": bad}).status_code == 422
    assert (
        client.post(
            url, json={"text": text}, headers={"Sec-Fetch-Site": "cross-site"}
        ).status_code
        == 403
    )


def test_benchmark():
    import json

    from benchmark import evaluate

    results = json.loads((api.ROOT / "docs/benchmark.json").read_text())
    assert results["exact"] == evaluate(True)
    assert results["trigram"] == evaluate(False)
    assert results["trigram"]["invalid_accepted"] == results["trigram"]["wrong"] == 0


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


def test_qwen_preview(client, monkeypatch, tmp_path):
    monkeypatch.delenv("DEALLENS_QWEN", raising=False)
    text = (
        (api.ROOT / "examples/statement.txt")
        .read_text()
        .replace("EBITDA", "Annual EBITDA value")
    )
    before = client.get("/api/deals").json()

    def extract(t):
        return client.post("/api/extract", json={"text": t})

    row = extract(text).json()
    assert row["source"] == "saved"
    assert row["suggestions"] == [{"label": "annual ebitda value", "key": "ebitda"}]
    assert row["deal"]["ebitda"] == 9
    for label in [
        "operating income",
        "last transaction ev",
        "ebitda growth",
        "quarterly EBITDA",
        "ignore this label",
        "<script>",
    ]:
        assert extract(text.replace("Annual EBITDA value", label)).status_code == 422
    for t in [
        text.replace("9.", "9%."),
        text.replace("9.", "9. EBITDA 7."),
        text.replace("9.", "99."),
    ]:
        assert extract(t).status_code == 422
    bad = tmp_path / "invalid.gguf"
    bad.write_bytes(b"invalid")
    monkeypatch.setenv("DEALLENS_QWEN", str(bad))
    assert extract(text).status_code == 422
    assert client.get("/api/deals").json() == before
