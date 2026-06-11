"""Shared fixtures and test configuration.

Mocks for ``llm_client`` and ``backend_client`` will be added in AG-02/AG-03 —
unit tests must never call the real LLM (spec section 11).
"""

import os

import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import create_app


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Skip @pytest.mark.llm tests unless RUN_LLM_TESTS=1 (set by `make test-llm`)."""
    if os.getenv("RUN_LLM_TESTS") == "1":
        return
    skip_llm = pytest.mark.skip(reason="LLM integration test — run with `make test-llm`")
    for item in items:
        if "llm" in item.keywords:
            item.add_marker(skip_llm)


@pytest.fixture()
def test_settings() -> Settings:
    return Settings(_env_file=None, agent_service_token="test-service-token")


@pytest.fixture()
def client(test_settings: Settings) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: test_settings
    return TestClient(app)
