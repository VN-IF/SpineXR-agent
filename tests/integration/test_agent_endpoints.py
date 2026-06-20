"""AG-P1-03: /v1/chat/respond (SSE) and /v1/report/generate end-to-end (mock LLM)."""

import json

from tests.conftest import FakeLLM


def _streamed_text(body: str) -> str:
    """Reconstruct the answer from SSE token events (chunks split words apart)."""
    text = ""
    for line in body.splitlines():
        if line.startswith("data: "):
            data = json.loads(line[len("data: ") :])
            if "text" in data:
                text += data["text"]
    return text


RESULT_JSON = {
    "model_version": "yolov11s-p2-v1.0",
    "detections": [
        {"label": "disc_space_narrowing", "label_vn": "hẹp khoang gian đốt", "confidence": 0.87, "vertebra": "L4-L5"},
    ],
}
AUTH = {"Authorization": "Bearer test-service-token"}


def test_chat_respond_streams_tokens_and_done(make_agent_client) -> None:
    fake = FakeLLM(drafts=["Phát hiện hẹp khoang gian đốt tại L4-L5 (độ tin cậy 0.87)."])
    client = make_agent_client(fake)
    res = client.post(
        "/v1/chat/respond",
        headers=AUTH,
        json={"result_json": RESULT_JSON, "history": [], "message": "Giải thích giúp tôi."},
    )
    assert res.status_code == 200
    assert "text/event-stream" in res.headers["content-type"]
    body = res.text
    assert "event: token" in body
    assert "event: done" in body
    answer = _streamed_text(body)
    assert "L4-L5" in answer
    assert "KHÔNG phải chẩn đoán y khoa" in answer  # disclaimer streamed


def test_chat_respond_requires_service_token(make_agent_client) -> None:
    client = make_agent_client(FakeLLM())
    res = client.post("/v1/chat/respond", json={"result_json": RESULT_JSON, "history": [], "message": "hi"})
    assert res.status_code == 401


def test_report_generate_returns_text_with_disclaimer(make_agent_client) -> None:
    fake = FakeLLM(drafts=["Bản nháp báo cáo: hẹp khoang gian đốt tại L4-L5 (độ tin cậy 0.87)."])
    client = make_agent_client(fake)
    res = client.post("/v1/report/generate", headers=AUTH, json={"result_json": RESULT_JSON})
    assert res.status_code == 200
    payload = res.json()
    assert "L4-L5" in payload["text"]
    assert "KHÔNG phải chẩn đoán y khoa" in payload["text"]
    assert payload["verdict"]["passed"] is True


def test_report_generate_requires_service_token(make_agent_client) -> None:
    client = make_agent_client(FakeLLM())
    res = client.post("/v1/report/generate", json={"result_json": RESULT_JSON})
    assert res.status_code == 401


def test_chat_respond_french_returns_french_disclaimer(make_agent_client) -> None:
    fake = FakeLLM(drafts=["Sténose du canal détectée en L4-L5 (confiance 0.87)."])
    client = make_agent_client(fake)
    res = client.post(
        "/v1/chat/respond",
        headers=AUTH,
        json={"result_json": RESULT_JSON, "history": [], "message": "Expliquez.", "language": "fr"},
    )
    assert res.status_code == 200
    answer = _streamed_text(res.text)
    assert "diagnostic médical" in answer  # French disclaimer marker


def test_chat_respond_rejects_unknown_language(make_agent_client) -> None:
    client = make_agent_client(FakeLLM())
    res = client.post(
        "/v1/chat/respond",
        headers=AUTH,
        json={"result_json": RESULT_JSON, "history": [], "message": "hi", "language": "de"},
    )
    assert res.status_code == 422
