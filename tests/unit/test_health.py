"""AG-01 acceptance criteria: GET /health returns {"status": "ok"}."""

from fastapi.testclient import TestClient


def test_health_returns_ok(client: TestClient) -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_health_propagates_request_id(client: TestClient) -> None:
    res = client.get("/health", headers={"X-Request-ID": "req-123"})
    assert res.headers["X-Request-ID"] == "req-123"


def test_health_generates_request_id_when_missing(client: TestClient) -> None:
    res = client.get("/health")
    assert res.headers["X-Request-ID"]
