"""POST /v1/chat/respond — explain results / answer questions over SSE (AG-P1-03)."""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.api.deps import get_llm_client, verify_service_token
from app.core.llm_client import LLMClient
from app.core.streaming import chunk_text, sse_event
from app.graph.build import build_graph
from app.schemas.agent import ChatRequest

logger = logging.getLogger("spinexr_agent.chat")

router = APIRouter(tags=["agent"])


@router.post("/v1/chat/respond", dependencies=[Depends(verify_service_token)])
async def chat_respond(req: ChatRequest, llm: Annotated[LLMClient, Depends(get_llm_client)]) -> StreamingResponse:
    graph = build_graph(llm)
    state = {
        "task": "chat",
        "language": req.language,
        "result_json": req.result_json,
        "history": [m.model_dump() for m in req.history],
        "message": req.message,
    }

    async def event_stream():
        try:
            result = await graph.ainvoke(state)
            for chunk in chunk_text(result.get("final", "")):
                yield sse_event("token", {"text": chunk})
            yield sse_event("done", {})
        except Exception:
            logger.exception("chat agent failed")
            yield sse_event("error", {"code": "agent_error", "message": "Đã xảy ra lỗi khi tạo câu trả lời."})

    return StreamingResponse(event_stream(), media_type="text/event-stream")
