"""POST /v1/report/generate — draft a report from result_json (AG-P1-03).

One-shot JSON (a report is a document, not a conversation; spec-phase-1 §6.2
allows stream or single response).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import get_llm_client, verify_service_token
from app.core.llm_client import LLMClient
from app.graph.build import build_graph
from app.schemas.agent import ReportRequest, ReportResponse

router = APIRouter(tags=["agent"])


@router.post("/v1/report/generate", dependencies=[Depends(verify_service_token)])
async def report_generate(req: ReportRequest, llm: Annotated[LLMClient, Depends(get_llm_client)]) -> ReportResponse:
    graph = build_graph(llm)
    result = await graph.ainvoke(
        {"task": "report", "language": req.language, "result_json": req.result_json, "history": [], "message": ""}
    )
    return ReportResponse(text=result.get("final", ""), verdict=result.get("verdict", {}))
