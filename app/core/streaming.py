"""SSE helpers for the chat endpoint (spec-phase-1 §6.4).

Phase-1 events are minimal: ``token`` / ``done`` / ``error``. We verify the whole
answer first, then deliver it as ``token`` chunks — never streaming unverified
clinical content (the safety trade-off: correctness over first-token latency).
"""

from __future__ import annotations

import json
from collections.abc import Iterator


def sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def chunk_text(text: str, words_per_chunk: int = 6) -> Iterator[str]:
    """Yield the text in small word-groups so the client can render progressively."""
    words = text.split(" ")
    for i in range(0, len(words), words_per_chunk):
        chunk = " ".join(words[i : i + words_per_chunk])
        # Preserve the trailing space between chunks (except the last).
        yield chunk if i + words_per_chunk >= len(words) else chunk + " "
