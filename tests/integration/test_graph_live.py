"""AG-P1-03 live test — full graph against real Mistral. Skipped unless RUN_LLM_TESTS=1.

Run with `make test-llm` (needs MISTRAL_API_KEY). Verifies the orchestrator →
synthesizer → verifier graph produces a non-empty Vietnamese answer ending with the
mandatory disclaimer, for both chat and report.
"""

import pytest

from app.config import get_settings
from app.core.llm_client import build_llm_client
from app.core.safety import has_disclaimer
from app.graph.build import build_graph

pytestmark = pytest.mark.llm

RESULT_JSON = {
    "model_version": "yolov11s-p2-v1.0",
    "detections": [
        {"label": "disc_space_narrowing", "label_vn": "hẹp khoang gian đốt", "confidence": 0.87, "vertebra": "L4-L5"},
        {"label": "osteophytes", "label_vn": "gai xương", "confidence": 0.71, "vertebra": "L3"},
        {"label": "vertebral_collapse", "label_vn": "xẹp đốt sống", "confidence": 0.63, "vertebra": "L1"},
    ],
}


async def test_chat_graph_real_mistral() -> None:
    graph = build_graph(build_llm_client(get_settings()))
    result = await graph.ainvoke(
        {"task": "chat", "result_json": RESULT_JSON, "history": [], "message": "Giải thích kết quả này giúp tôi."}
    )
    assert result["final"].strip()
    assert has_disclaimer(result["final"])


async def test_report_graph_real_mistral() -> None:
    graph = build_graph(build_llm_client(get_settings()))
    result = await graph.ainvoke({"task": "report", "result_json": RESULT_JSON, "history": [], "message": ""})
    assert result["final"].strip()
    assert has_disclaimer(result["final"])
