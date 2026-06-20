"""Request/response schemas for the agent endpoints (spec-phase-1 §6.3 + §5.2).

The agent only ever receives JSON: the YOLO ``result_json``, the chat history, and
the new message — never an image (spec §3.2).
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

# Output language requested by the backend (project serves vi/en/fr doctors).
Language = Literal["vi", "en", "fr"]


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    result_json: dict[str, Any]
    history: list[ChatMessage] = Field(default_factory=list)
    message: str
    language: Language = "vi"


class ReportRequest(BaseModel):
    result_json: dict[str, Any]
    language: Language = "vi"


class ReportResponse(BaseModel):
    text: str
    verdict: dict[str, Any] = Field(default_factory=dict)
