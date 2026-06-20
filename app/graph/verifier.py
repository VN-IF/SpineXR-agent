"""Verifier node (AG-P1-03) — the medical safety gate.

Separating *generation* (synthesizer) from *verification* is the reason the graph
has multiple nodes even in Phase 1 (spec-phase-1 §6.3). Two checks:
  1. Deterministic (``core.safety``): guarantee the disclaimer, flag forbidden
     clinical assertions. This is the hard gate.
  2. LLM-as-judge grounding: every claim about a detection/vertebra/confidence must
     match ``result_json`` (spec allows LLM-judge, §6.3).

Not passed and revisions remain → send back to the synthesizer with the reason.
Revisions exhausted → return a safe fallback rather than risk unverified content.
"""

from __future__ import annotations

import json
import logging

from app.core.llm_client import LLMClient
from app.core.safety import enforce_output, ensure_disclaimer
from app.graph.state import AgentState
from app.prompts import load_prompt

logger = logging.getLogger("spinexr_agent.verifier")

_FALLBACK = (
    "Xin lỗi, tôi chưa thể đưa ra nội dung đảm bảo an toàn và bám sát kết quả cho yêu cầu này. "
    "Vui lòng xem trực tiếp các phát hiện trong kết quả và đánh giá của bác sĩ."
)


def _extract_json(text: str) -> dict | None:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        parsed = json.loads(text[start : end + 1])
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        return None


async def _grounding_judge(llm: LLMClient, result_json: dict, draft: str) -> dict:
    system, _ = load_prompt("system_verifier")
    data = json.dumps(result_json, ensure_ascii=False, indent=2)
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": f"[DATA result_json]\n{data}\n[/DATA]\n\n[DRAFT]\n{draft}\n[/DRAFT]"},
    ]
    response = await llm.complete(messages, temperature=0.0, max_tokens=300)
    parsed = _extract_json(response.content or "")
    if parsed is None:
        # Fail-open on grounding only — the deterministic gate still blocks the
        # dangerous forbidden patterns. Logged so it is visible in trials.
        logger.warning("agent.guardrail_triggered: grounding judge returned unparseable output")
        return {"grounded": True, "forbidden": False, "reason": "judge-unparseable"}
    return parsed


async def verifier(state: AgentState, llm: LLMClient, max_revisions: int) -> dict:
    draft = state.get("draft", "")
    checked = enforce_output(draft)  # disclaimer guaranteed + forbidden flagged
    judge = await _grounding_judge(llm, state.get("result_json", {}), draft)

    grounded = bool(judge.get("grounded", True))
    judge_forbidden = bool(judge.get("forbidden", False))
    passed = checked.is_clean and grounded and not judge_forbidden

    reasons: list[str] = []
    if checked.forbidden_hits:
        reasons.append(f"vi phạm ranh giới (forbidden): {checked.forbidden_hits}")
    if not grounded:
        reasons.append("claim không khớp dữ liệu kết quả (grounding)")
    if judge_forbidden:
        reasons.append("bộ kiểm chứng đánh dấu nội dung vượt ranh giới")
    if judge.get("reason"):
        reasons.append(str(judge["reason"]))
    verdict = {
        "passed": passed,
        "grounded": grounded,
        "forbidden_hits": checked.forbidden_hits,
        "reason": "; ".join(reasons) or "đạt",
    }

    if passed:
        return {"final": checked.text, "verdict": verdict}

    revision = state.get("revision", 0)
    if revision < max_revisions:
        logger.warning("agent.guardrail_triggered: draft rejected (revision %d): %s", revision, verdict["reason"])
        return {"revision": revision + 1, "verdict": verdict}

    logger.warning("agent.guardrail_triggered: revisions exhausted, returning safe fallback")
    fallback, _ = ensure_disclaimer(_FALLBACK)
    verdict["exhausted"] = True
    return {"final": fallback, "verdict": verdict}


def route_after_verifier(state: AgentState) -> str:
    """END once a final answer exists (passed or safe fallback); else revise."""
    return "end" if state.get("final") else "synthesizer"
