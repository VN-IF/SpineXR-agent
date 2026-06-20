"""LangGraph state for the Phase-1 agent (AG-P1-03).

The agent is stateless across turns: the backend sends the full chat history each
call (spec-phase-1 §6.3). This TypedDict is the per-invocation working state that
flows orchestrator → synthesizer → verifier (→ synthesizer, bounded loop).
"""

from __future__ import annotations

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    # ── Inputs (set by the endpoint) ──
    task: str  # "chat" | "report"
    language: str  # "vi" | "en" | "fr" — output language (from backend)
    result_json: dict[str, Any]  # YOLO detections (the only source of truth)
    history: list[dict[str, str]]  # prior chat turns [{"role","content"}], chat only
    message: str  # current user message, chat only

    # ── Working fields ──
    blocked: bool  # input safety blocked the request (orchestrator)
    draft: str  # synthesizer output, pending verification
    revision: int  # how many times the verifier sent the draft back
    verdict: dict[str, Any]  # verifier result {passed, grounded, forbidden_hits, reason}
    final: str  # the verified, disclaimer-bearing answer to return
