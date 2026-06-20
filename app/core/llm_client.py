"""Provider-neutral LLM client abstraction (AG-02).

Agents (``app/agents/*``) depend only on this module, never on a vendor SDK
directly — so swapping or adding a provider later does not touch agent code
(project decision 2026-06-11). The only implementation today is Mistral.

No LangChain: the Mistral SDK is called directly (spec section 11).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

from app.config import Settings

# ── Provider-neutral types ───────────────────────────────────────────────────


@dataclass
class ToolCall:
    """A tool/function call requested by the model."""

    id: str
    name: str
    arguments: str  # raw JSON string as returned by the model


@dataclass
class Usage:
    input_tokens: int
    output_tokens: int


@dataclass
class LLMResponse:
    """Result of a non-streaming completion."""

    content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)
    finish_reason: str | None = None
    usage: Usage | None = None


@dataclass
class StreamDelta:
    """One incremental chunk from a streaming completion.

    ``text`` is the token delta (None on non-text chunks). ``usage`` and
    ``finish_reason`` are populated on the final chunk(s).
    """

    text: str | None = None
    tool_calls: list[ToolCall] | None = None
    finish_reason: str | None = None
    usage: Usage | None = None


Messages = list[dict[str, Any]]
Tools = list[dict[str, Any]] | None


class LLMClient(ABC):
    """Interface every provider implementation must satisfy."""

    @abstractmethod
    async def complete(
        self,
        messages: Messages,
        *,
        tools: Tools = None,
        tool_choice: str | dict | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> LLMResponse: ...

    @abstractmethod
    def stream(
        self,
        messages: Messages,
        *,
        tools: Tools = None,
        tool_choice: str | dict | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> AsyncIterator[StreamDelta]:
        """Return an async iterator of :class:`StreamDelta`.

        NOTE: streaming LLM calls are never retried (spec section 11).
        """
        ...


# ── Mistral implementation ───────────────────────────────────────────────────


def _content_to_text(content: Any) -> str | None:
    """Mistral message content is ``str | list[chunk] | None``; flatten to text."""
    if content is None or isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [c.text for c in content if getattr(c, "type", None) == "text" and getattr(c, "text", None)]
        return "".join(parts) if parts else None
    return str(content)


def _map_tool_calls(raw: Any) -> list[ToolCall]:
    calls: list[ToolCall] = []
    for tc in raw or []:
        fn = tc.function
        args = fn.arguments
        # The SDK may hand back a dict instead of a JSON string for arguments.
        calls.append(ToolCall(id=tc.id or "", name=fn.name, arguments=args if isinstance(args, str) else _dumps(args)))
    return calls


def _dumps(value: Any) -> str:
    import json

    return json.dumps(value, ensure_ascii=False)


def _map_usage(raw: Any) -> Usage | None:
    if raw is None:
        return None
    return Usage(input_tokens=raw.prompt_tokens or 0, output_tokens=raw.completion_tokens or 0)


class MistralClient(LLMClient):
    """Adapter around the official ``mistralai`` SDK (v1.x)."""

    def __init__(self, api_key: str, model: str, *, client: Any | None = None) -> None:
        # ``client`` injection keeps unit tests off the network (spec section 11).
        if client is None:
            from mistralai import Mistral

            client = Mistral(api_key=api_key)
        self._client = client
        self._model = model

    async def complete(
        self,
        messages: Messages,
        *,
        tools: Tools = None,
        tool_choice: str | dict | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        resp = await self._client.chat.complete_async(
            model=self._model,
            messages=messages,
            tools=tools,
            tool_choice=tool_choice,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        choice = resp.choices[0]
        message = choice.message
        return LLMResponse(
            content=_content_to_text(message.content),
            tool_calls=_map_tool_calls(message.tool_calls),
            finish_reason=choice.finish_reason,
            usage=_map_usage(resp.usage),
        )

    async def stream(
        self,
        messages: Messages,
        *,
        tools: Tools = None,
        tool_choice: str | dict | None = None,
        temperature: float = 0.0,
        max_tokens: int | None = None,
    ) -> AsyncIterator[StreamDelta]:
        event_stream = await self._client.chat.stream_async(
            model=self._model,
            messages=messages,
            tools=tools,
            tool_choice=tool_choice,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        async for event in event_stream:
            chunk = event.data
            usage = _map_usage(getattr(chunk, "usage", None))
            if not chunk.choices:
                # Some providers emit a trailing usage-only chunk with no choices.
                if usage is not None:
                    yield StreamDelta(usage=usage)
                continue
            choice = chunk.choices[0]
            delta = choice.delta
            tool_calls = _map_tool_calls(getattr(delta, "tool_calls", None)) or None
            yield StreamDelta(
                text=_content_to_text(getattr(delta, "content", None)),
                tool_calls=tool_calls,
                finish_reason=choice.finish_reason,
                usage=usage,
            )


# ── Factory ──────────────────────────────────────────────────────────────────


def build_llm_client(settings: Settings) -> LLMClient:
    """Construct the configured provider client (default: Mistral)."""
    provider = settings.llm_provider.lower()
    if provider == "mistral":
        if not settings.mistral_api_key:
            raise ValueError("MISTRAL_API_KEY is not set")
        return MistralClient(settings.mistral_api_key, settings.llm_model)
    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.llm_provider!r}")
