"""AG-02: MistralClient maps the SDK response shape to provider-neutral types.

The fake objects mirror the real ``mistralai`` 1.x model fields (verified by
introspection): ChatCompletionResponse.choices[].message{content,tool_calls},
.usage{prompt_tokens,completion_tokens}; streaming chunks use .delta instead.
No network — a fake client is injected.
"""

from types import SimpleNamespace as NS
from unittest.mock import AsyncMock

import pytest

from app.config import Settings
from app.core.llm_client import MistralClient, build_llm_client


def _tool_call(name: str, arguments, call_id: str = "tc_1"):
    return NS(id=call_id, type="function", index=0, function=NS(name=name, arguments=arguments))


def _agen(events):
    async def gen():
        for ev in events:
            yield ev

    return gen()


def _mistral(*, complete=None, stream_events=None) -> MistralClient:
    chat = NS(
        complete_async=AsyncMock(return_value=complete),
        stream_async=AsyncMock(return_value=_agen(stream_events or [])),
    )
    return MistralClient("fake-key", "mistral-large-latest", client=NS(chat=chat))


async def test_complete_maps_content_and_usage() -> None:
    resp = NS(
        choices=[NS(message=NS(content="Xin chào", tool_calls=None), finish_reason="stop")],
        usage=NS(prompt_tokens=12, completion_tokens=7),
    )
    result = await _mistral(complete=resp).complete([{"role": "user", "content": "hi"}])

    assert result.content == "Xin chào"
    assert result.finish_reason == "stop"
    assert result.usage.input_tokens == 12
    assert result.usage.output_tokens == 7
    assert result.tool_calls == []


async def test_complete_maps_tool_calls() -> None:
    resp = NS(
        choices=[
            NS(
                message=NS(content=None, tool_calls=[_tool_call("get_run_result", '{"run_id": "r1"}')]),
                finish_reason="tool_calls",
            )
        ],
        usage=NS(prompt_tokens=20, completion_tokens=3),
    )
    result = await _mistral(complete=resp).complete([{"role": "user", "content": "explain"}])

    assert result.content is None
    assert len(result.tool_calls) == 1
    assert result.tool_calls[0].name == "get_run_result"
    assert result.tool_calls[0].arguments == '{"run_id": "r1"}'


async def test_complete_serialises_dict_arguments() -> None:
    # The SDK occasionally returns arguments as a dict rather than a JSON string.
    resp = NS(
        choices=[NS(message=NS(content=None, tool_calls=[_tool_call("f", {"k": "v"})]), finish_reason="tool_calls")],
        usage=NS(prompt_tokens=1, completion_tokens=1),
    )
    result = await _mistral(complete=resp).complete([{"role": "user", "content": "x"}])

    assert result.tool_calls[0].arguments == '{"k": "v"}'


async def test_stream_yields_text_then_usage() -> None:
    events = [
        NS(data=NS(choices=[NS(delta=NS(content="Kết ", tool_calls=None), finish_reason=None)], usage=None)),
        NS(data=NS(choices=[NS(delta=NS(content="quả", tool_calls=None), finish_reason="stop")], usage=None)),
        # trailing usage-only chunk with no choices
        NS(data=NS(choices=[], usage=NS(prompt_tokens=30, completion_tokens=8))),
    ]
    deltas = [d async for d in _mistral(stream_events=events).stream([{"role": "user", "content": "hi"}])]

    text = "".join(d.text for d in deltas if d.text)
    assert text == "Kết quả"
    assert deltas[-1].usage.input_tokens == 30
    assert deltas[-1].usage.output_tokens == 8


def test_build_llm_client_requires_api_key() -> None:
    with pytest.raises(ValueError, match="MISTRAL_API_KEY"):
        build_llm_client(Settings(_env_file=None, llm_provider="mistral", mistral_api_key=""))


def test_build_llm_client_rejects_unknown_provider() -> None:
    with pytest.raises(ValueError, match="Unsupported LLM_PROVIDER"):
        build_llm_client(Settings(_env_file=None, llm_provider="openai", mistral_api_key="x"))


def test_build_llm_client_returns_mistral() -> None:
    client = build_llm_client(Settings(_env_file=None, llm_provider="mistral", mistral_api_key="key"))
    assert isinstance(client, MistralClient)
