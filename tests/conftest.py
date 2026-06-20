"""Shared fixtures and test configuration.

Unit tests must never call the real LLM (spec §11). ``FakeLLM`` stands in for the
provider client: it returns the verifier verdict when it sees the verifier prompt,
otherwise it hands back the next scripted synthesizer draft.
"""

import os
from collections.abc import AsyncIterator

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_llm_client
from app.config import Settings, get_settings
from app.core.llm_client import LLMClient, LLMResponse, StreamDelta
from app.main import create_app

_PASS_VERDICT = '{"grounded": true, "forbidden": false, "reason": "đạt"}'


class FakeLLM(LLMClient):
    """Scripted LLM. ``drafts`` are returned one-per synthesizer call; the verifier
    prompt (contains "KIỂM CHỨNG") gets ``verdict``."""

    def __init__(self, drafts: list[str] | None = None, verdict: str = _PASS_VERDICT) -> None:
        self.drafts = list(drafts or ["Phát hiện mẫu tại L4-L5."])
        self.verdict = verdict
        self.synth_calls = 0
        self.verify_calls = 0

    async def complete(self, messages, **kwargs) -> LLMResponse:
        system = " ".join(m.get("content", "") for m in messages if m.get("role") == "system")
        if "KIỂM CHỨNG" in system:
            self.verify_calls += 1
            return LLMResponse(content=self.verdict, finish_reason="stop")
        self.synth_calls += 1
        content = self.drafts.pop(0) if self.drafts else "Phát hiện mẫu tại L4-L5."
        return LLMResponse(content=content, finish_reason="stop")

    async def stream(self, messages, **kwargs) -> AsyncIterator[StreamDelta]:  # pragma: no cover - graph uses complete
        yield StreamDelta(text="")


@pytest.fixture()
def make_agent_client():
    """Factory: build a TestClient whose LLM is a given FakeLLM and auth is wired."""

    def _factory(fake: FakeLLM, token: str = "test-service-token") -> TestClient:
        app = create_app()
        app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, agent_service_token=token)
        app.dependency_overrides[get_llm_client] = lambda: fake
        return TestClient(app)

    return _factory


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
