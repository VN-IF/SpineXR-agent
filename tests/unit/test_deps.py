"""verify_service_token — the auth dependency every agent endpoint will use (spec section 5.2)."""

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient

from app.api.deps import verify_service_token
from app.config import Settings, get_settings
from app.main import create_app


def _client_with_protected_route(settings: Settings) -> TestClient:
    app = create_app()

    @app.get("/protected", dependencies=[Depends(verify_service_token)])
    async def protected() -> dict:
        return {"ok": True}

    app.dependency_overrides[get_settings] = lambda: settings
    return TestClient(app)


@pytest.fixture()
def client() -> TestClient:
    return _client_with_protected_route(Settings(_env_file=None, agent_service_token="secret-token"))


def test_valid_token_passes(client: TestClient) -> None:
    res = client.get("/protected", headers={"Authorization": "Bearer secret-token"})
    assert res.status_code == 200


def test_missing_header_rejected(client: TestClient) -> None:
    assert client.get("/protected").status_code == 401


def test_wrong_token_rejected(client: TestClient) -> None:
    res = client.get("/protected", headers={"Authorization": "Bearer wrong-token"})
    assert res.status_code == 401


def test_unconfigured_server_token_rejects_everything() -> None:
    client = _client_with_protected_route(Settings(_env_file=None, agent_service_token=""))
    res = client.get("/protected", headers={"Authorization": "Bearer anything"})
    assert res.status_code == 401
