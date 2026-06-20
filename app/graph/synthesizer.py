"""Synthesizer node (AG-P1-03): generate the chat answer / report draft.

The draft is produced buffered (not streamed) so the verifier can check it before
anything reaches the doctor — we never stream unverified clinical content.
"""

from __future__ import annotations

import json

from app.core.languages import DEFAULT_LANGUAGE, DISCLAIMERS, LANGUAGE_NAMES, normalize_language
from app.core.llm_client import LLMClient
from app.graph.state import AgentState
from app.prompts import load_prompt


def _data_block(result_json: dict) -> str:
    payload = json.dumps(result_json, ensure_ascii=False, indent=2)
    return f"[DATA result_json]\n{payload}\n[/DATA]"


def _system_prompt(task: str) -> str:
    guardrails, _ = load_prompt("guardrails")
    role, _ = load_prompt("system_report" if task == "report" else "system_chat")
    return f"{guardrails}\n\n---\n\n{role}"


def _language_directive(language: str) -> str:
    language = normalize_language(language)
    name = LANGUAGE_NAMES[language]
    return (
        f"OUTPUT LANGUAGE: {name}. The ENTIRE response MUST be written in {name}.\n"
        f"End the response with EXACTLY this disclaimer line, verbatim:\n{DISCLAIMERS[language]}"
    )


def _revision_note(state: AgentState) -> str | None:
    verdict = state.get("verdict")
    if state.get("revision", 0) > 0 and verdict and not verdict.get("passed", True):
        reason = verdict.get("reason") or "bản nháp trước chưa đạt yêu cầu an toàn/đối chiếu dữ liệu"
        return f"Bản nháp trước bị từ chối vì: {reason}. Hãy viết lại tuân thủ đầy đủ ranh giới và chỉ bám sát dữ liệu."
    return None


async def synthesizer(state: AgentState, llm: LLMClient) -> dict:
    task = state.get("task", "chat")
    messages: list[dict[str, str]] = [
        {"role": "system", "content": _system_prompt(task)},
        {"role": "system", "content": _language_directive(state.get("language", DEFAULT_LANGUAGE))},
        {"role": "system", "content": _data_block(state.get("result_json", {}))},
    ]

    note = _revision_note(state)
    if note:
        messages.append({"role": "system", "content": note})

    if task == "report":
        messages.append({"role": "user", "content": "Hãy viết bản nháp báo cáo từ dữ liệu trên."})
    else:
        messages.extend(state.get("history", []))
        messages.append({"role": "user", "content": state.get("message", "")})

    response = await llm.complete(messages, temperature=0.2, max_tokens=900)
    return {"draft": response.content or ""}
