"""AG-02: Tracer wraps Langfuse and degrades to a no-op without keys."""

from unittest.mock import MagicMock

from app.config import Settings
from app.core.llm_client import Usage
from app.core.tracing import Tracer, build_tracer, hash_case_id


def test_hash_case_id_is_stable_and_not_raw() -> None:
    raw = "case-abc-123"
    h = hash_case_id(raw)
    assert h == hash_case_id(raw)  # deterministic
    assert raw not in h
    assert len(h) == 16


def test_noop_tracer_does_nothing() -> None:
    tracer = Tracer(None)
    assert tracer.enabled is False
    with tracer.generation(name="copilot", model="m", input=[]) as gen:
        gen.update(output="x", usage=Usage(1, 2))  # must not raise
    tracer.flush()  # must not raise


def test_build_tracer_without_keys_is_noop() -> None:
    tracer = build_tracer(Settings(_env_file=None, langfuse_public_key="", langfuse_secret_key=""))
    assert tracer.enabled is False


def test_generation_passes_prompt_version_and_metadata() -> None:
    gen = MagicMock()
    cm = MagicMock()
    cm.__enter__.return_value = gen
    cm.__exit__.return_value = False
    client = MagicMock()
    client.start_as_current_observation.return_value = cm

    tracer = Tracer(client)
    with tracer.generation(
        name="copilot",
        model="mistral-large-latest",
        input=[{"role": "user", "content": "hi"}],
        prompt_version="1.0",
        mode="copilot",
        case_id="case-xyz",
    ) as handle:
        handle.update(output="Kết quả", usage=Usage(10, 4))

    kwargs = client.start_as_current_observation.call_args.kwargs
    assert kwargs["as_type"] == "generation"
    assert kwargs["model"] == "mistral-large-latest"
    assert kwargs["version"] == "1.0"
    assert kwargs["metadata"]["mode"] == "copilot"
    assert kwargs["metadata"]["prompt_version"] == "1.0"
    assert kwargs["metadata"]["case_id_hash"] == hash_case_id("case-xyz")
    assert "case-xyz" not in kwargs["metadata"]["case_id_hash"]

    gen.update.assert_called_once_with(output="Kết quả", usage_details={"input": 10, "output": 4})
