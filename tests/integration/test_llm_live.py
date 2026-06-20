"""AG-02 integration test — real Mistral call. Skipped unless RUN_LLM_TESTS=1.

Run with: ``make test-llm`` (needs MISTRAL_API_KEY; LANGFUSE_* optional — if set,
a real trace is emitted and flushed for manual verification on Langfuse).
"""

import pytest

from app.config import get_settings
from app.core.llm_client import build_llm_client
from app.core.tracing import build_tracer

pytestmark = pytest.mark.llm


async def test_mistral_stream_real() -> None:
    settings = get_settings()
    client = build_llm_client(settings)
    tracer = build_tracer(settings)

    messages = [{"role": "user", "content": "Trả lời thật ngắn gọn bằng tiếng Việt: 1 + 1 bằng mấy?"}]
    collected: list[str] = []
    with tracer.generation(name="ag02-smoke", model=settings.llm_model, input=messages, prompt_version="0.0") as gen:
        async for delta in client.stream(messages, max_tokens=32):
            if delta.text:
                collected.append(delta.text)
        gen.update(output="".join(collected))
    tracer.flush()

    assert "".join(collected).strip(), "expected a non-empty streamed response"
