"""Request/response schemas for the agent endpoints (spec-phase-1 §6.3 + §5.2).

The agent only ever receives JSON: the YOLO ``result_json``, the chat history, and
the new message — never an image (spec §3.2).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    result_json: dict[str, Any]
    history: list[ChatMessage] = Field(default_factory=list)
    message: str


class ReportRequest(BaseModel):
    result_json: dict[str, Any]


class ReportResponse(BaseModel):
    text: str
    verdict: dict[str, Any] = Field(default_factory=dict)
