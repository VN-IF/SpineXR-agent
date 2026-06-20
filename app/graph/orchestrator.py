"""Orchestrator node (AG-P1-03).

Phase-1 is lean: no tools, no retrieval. The orchestrator only runs input safety
(prompt-injection) on the doctor's chat message and short-circuits to a polite
refusal if needed; otherwise it hands off to the synthesizer.
"""

from __future__ import annotations

from app.core.languages import DEFAULT_LANGUAGE, REFUSAL, normalize_language
from app.core.safety import check_input, ensure_disclaimer
from app.graph.state import AgentState


async def orchestrator(state: AgentState) -> dict:
    message = state.get("message", "")
    if state.get("task") == "chat" and message:
        if check_input(message).blocked:
            language = normalize_language(state.get("language", DEFAULT_LANGUAGE))
            final, _ = ensure_disclaimer(REFUSAL[language], language)
            return {"blocked": True, "final": final}
    return {"blocked": False, "revision": 0}


def route_after_orchestrator(state: AgentState) -> str:
    """Routing token mapped to nodes in build.py (END if input was blocked)."""
    return "end" if state.get("blocked") else "synthesizer"
