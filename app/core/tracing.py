"""Langfuse observability wrapper (AG-02, spec section 8.4).

Every LLM call should run inside :meth:`Tracer.generation` so it shows up as a
Langfuse ``generation`` tagged with ``model_version`` and ``prompt_version``
(plus ``mode`` and a hashed ``case_id`` — never the raw id). When Langfuse keys
are absent the tracer degrades to a no-op so local dev and unit tests run
without an account.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from app.config import Settings
from app.core.llm_client import Usage


def hash_case_id(case_id: str) -> str:
    """Stable non-reversible id for tracing — raw case_id must never leave the service."""
    return hashlib.sha256(case_id.encode("utf-8")).hexdigest()[:16]


class _GenerationHandle:
    """Uniform update surface over a real Langfuse generation or a no-op."""

    def __init__(self, generation: Any | None) -> None:
        self._generation = generation

    def update(self, *, output: Any | None = None, usage: Usage | None = None) -> None:
        if self._generation is None:
            return
        kwargs: dict[str, Any] = {}
        if output is not None:
            kwargs["output"] = output
        if usage is not None:
            kwargs["usage_details"] = {"input": usage.input_tokens, "output": usage.output_tokens}
        if kwargs:
            self._generation.update(**kwargs)


class Tracer:
    """Thin Langfuse facade. ``client=None`` makes every method a no-op."""

    def __init__(self, client: Any | None) -> None:
        self._client = client

    @property
    def enabled(self) -> bool:
        return self._client is not None

    @contextmanager
    def generation(
        self,
        *,
        name: str,
        model: str,
        input: Any,
        prompt_version: str | None = None,
        mode: str | None = None,
        case_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Iterator[_GenerationHandle]:
        if self._client is None:
            yield _GenerationHandle(None)
            return

        meta = dict(metadata or {})
        if mode:
            meta["mode"] = mode
        if case_id:
            meta["case_id_hash"] = hash_case_id(case_id)
        if prompt_version:
            meta["prompt_version"] = prompt_version

        with self._client.start_as_current_observation(
            name=name,
            as_type="generation",
            model=model,
            input=input,
            version=prompt_version,  # canonical home for prompt_version in Langfuse
            metadata=meta,
        ) as generation:
            yield _GenerationHandle(generation)

    def flush(self) -> None:
        if self._client is not None:
            self._client.flush()


def build_tracer(settings: Settings) -> Tracer:
    """Real Langfuse when both keys are set, otherwise a no-op tracer."""
    if settings.langfuse_public_key and settings.langfuse_secret_key:
        from langfuse import Langfuse

        client = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )
        return Tracer(client)
    return Tracer(None)
