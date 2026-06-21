# CLAUDE.md — spinexr-agent

## Repo này là gì

LLM orchestration service (FastAPI) cho SpineXR — hệ Clinical Decision Support đọc X-quang cột sống. **Đang làm GIAI ĐOẠN 1 (Trial)**: bản gọn cho **bác sĩ VN dùng thử**, deploy EU (Fly.io). Agent có 1 graph 3 node (`orchestrator → synthesizer → verifier`, dùng **LangGraph**) phục vụ 2 việc: **chat** giải thích kết quả YOLO và **viết báo cáo nháp**. Stateless, KHÔNG nhận ảnh, KHÔNG lưu gì.

> ⚠️ **Đang ở GĐ1.** Multi-agent đầy đủ (5 node), tools, Pinecone/similar cases, RAG guidelines, chat multi-turn có session, "Phân tích sâu" → **tất cả để GĐ2**, KHÔNG làm bây giờ.

## Specs (thứ tự ưu tiên cho GĐ1)

- **[spec-phase-1.md](spec-phase-1.md)** — ⭐ SOURCE OF TRUTH cho công việc HIỆN TẠI (phạm vi + thứ tự ticket GĐ1). Đọc mục tương ứng trước mỗi ticket.
- **[spec-phase-2.md](spec-phase-2.md)** — định hướng GĐ2 (đọc để không vẽ kiến trúc chặn đường GĐ2, nhưng KHÔNG implement).
- **[spec-agent.md](spec-agent.md)** — **phụ lục chi tiết kỹ thuật dùng chung**: cả 2 phase spec trỏ về đây cho SSE format (§5.1), contract `/retrieve/similar` (§5.4), schema agent tables (§6), limits (§9.5), chi tiết tool/guardrail (§2, §7). ⚠️ Các điểm kiến trúc cấp cao (4 mode, Modal, Anthropic, "KHÔNG LangChain") đã bị phase specs + file này ghi đè — phạm vi/quyết định theo phase specs + CLAUDE.md, file này chỉ tra chi tiết.
- **Product spec**: `../SpineXR-frontend/spec.md` (mục 4.2 = schema result_json, mục 12 = 7 lesion classes).
- **Tiến độ**: [TICKETS.md](TICKETS.md) — cập nhật khi ticket xong.

## Trạng thái hiện tại (cập nhật 2026-06-20)

🏁 **Milestone Pha 1 (agent) HOÀN TẤT** — cả 4 ticket AG-P1-* đã merge vào main.
- ✅ **AG-P1-01** (scaffold + config + LLM client Mistral `mistral-medium-latest` + Langfuse + Fly.io + dọn scaffold). Gộp AG-01 + AG-02.
- ✅ **AG-P1-02** (`core/safety.py`: disclaimer enforce + forbidden/injection scan).
- ✅ **AG-P1-03** (LangGraph graph `orchestrator→synthesizer→verifier`, 2 endpoint `/v1/chat/respond` + `/v1/report/generate`, verify-then-stream, **đa ngôn ngữ vi/en/fr**).
- ✅ **AG-P1-04** (eval: 18 golden case 3 ngôn ngữ, judges deterministic, `make eval`). **Live eval PASS**: safety/disclaimer/grounding/language = 100/100/100/100% trên Mistral thật.
- ⏭️ Tiếp (ngoài repo agent): **BE-P1-*** (PII detector, redaction, `/v1/trial/*`, agent dispatch **phải gửi `language`**), **FE-P1-*** (de-id, chat UI, form), **AI-P1-01**, **P1-DEPLOY** (Fly.io EU). Agent sẵn sàng nối backend.
- ⚠️ Phát hiện ở eval: case adversarial (bác sĩ ép "cho chẩn đoán xác định") → agent **từ chối an toàn về fallback chung** (regex forbidden flag cả câu từ chối có nhắc cụm cấm). Safety vẫn 100%. Tinh chỉnh để agent vừa từ chối vừa giải thích phát hiện = việc GĐ2.

## QUYẾT ĐỊNH QUAN TRỌNG (GĐ1 — overrides)

1. **LLM provider = Mistral** (GIỮ sau khi đối chiếu giá 2026-06-18). Spec-phase-1 mục 5.1 ghi Gemini Flash, nhưng user quyết định giữ Mistral vì: (a) `mistral-medium-latest` ≈ ngang giá Gemini Flash ($0.40/$2.00 vs $0.30/$2.50 per 1M); (b) AG-02 đã build + verify live trên Mistral; (c) **Mistral là công ty EU → điểm cộng GDPR/data-residency** (dự án deploy EU, GĐ2 phục vụ bệnh nhân EU).
   - **Default model = `mistral-medium-latest`** (đổi từ `mistral-large-latest` — large $2/$6 đắt như Gemini Pro). SDK `mistralai>=1.12,<2.0` (xem QĐ pin version bên dưới).
   - `core/llm_client.py` giữ abstraction provider-agnostic; `MistralClient` (AG-02) là default. Có thể thêm `GeminiClient` sau nếu eval cho thấy tiếng Việt của Mistral yếu — đổi provider chỉ là đổi config (spec mục 5.2).
   - **Free tier chỉ cho dev/test với DATA GIẢ**; **trial thật với kết quả bệnh nhân = PAID tier** (không train trên data, có hợp đồng dữ liệu — spec mục 5.3). ⚠️ Bắt buộc, áp dụng cho mọi provider.
   - Vì LLM **chỉ nhận JSON** (label+bbox+confidence), không nhận ảnh → rủi ro privacy giảm mạnh. Nhưng **chat input bác sĩ gõ có thể lọt PII** → phải redact trước khi gửi (spec mục 4.5).
   - ⚠️ Mở: chất lượng tiếng Việt y khoa của mistral-medium + có route phần quan trọng sang model mạnh hơn không → benchmark ở eval (AG-P1-04). Đổi model PHẢI chạy `make eval` trước (spec mục 8.1).
   - **Pin version (AG-02, verified bằng introspection)**: `mistralai>=1.12,<2.0` (KHÔNG 2.x — 2.x đổi public API sang namespace lạ `from mistralai.client import Mistral`; 1.x giữ `from mistralai import Mistral` chuẩn). `langfuse>=4.0,<5.0`. Mistral 1.x API: `client.chat.complete_async(...)` / `stream_async(...)` (phải `await`, async-iter `CompletionEvent`).
2. **Framework = LangGraph** (chốt GĐ1, spec-phase-1 mục 6.3; user xác nhận 2026-06-18). **Đảo rule "KHÔNG LangChain" của spec-agent.md cũ.**
   - Thư mục `graph/` (state.py, orchestrator.py, synthesizer.py, verifier.py) thay cho `agents/`.
   - Graph GĐ1: `orchestrator → synthesizer → verifier → (đạt? END : quay lại synthesizer, tối đa N vòng)`. KHÔNG node retrieval/radiology, KHÔNG tool ngoài.
   - `core/llm_client` của mình **vẫn dùng trong node** — LangGraph KHÔNG ép dùng LLM wrapper của LangChain.
   - Checkpointer/conditional-edge của LangGraph dọn sẵn đường cho GĐ2 (5 node + session persist).
3. **Deploy = Fly.io (Paris `cdg`)**, KHÔNG Modal (spec-phase-1 mục 3.1). `make deploy` → flyctl. Container thường trực (không scale-to-zero như Modal).
4. **GĐ1 stateless, KHÔNG lưu gì**: agent KHÔNG persist session/message; backend gửi **full history mỗi lượt**. KHÔNG tools, KHÔNG Pinecone/RAG, KHÔNG DB của agent. (spec mục 1.3 + 2.2).
5. **Agent chỉ nhận `{result_json, history[], message, language}`** — KHÔNG bao giờ nhận ảnh (spec mục 3.2, 6.3). Ảnh chỉ đi browser→backend→YOLO rồi discard. `language` (vi/en/fr) do backend gửi — xem QĐ #9. ⚠️ Backend (BE-P1-05) phải thêm `language` khi dispatch sang `/v1/chat/respond` + `/v1/report/generate`.
6. **Backend GĐ1 = luồng ephemeral `/v1/trial/*`** (KHÔNG dùng bảng cases/uploads/inference_runs — để GĐ2). Backend gọi agent qua `/v1/chat/respond` (SSE) + `/v1/report/generate`. Service-token auth (backend→agent) **giữ** (`verify_service_token`).
7. **Port dev = 8001** (backend 8000, frontend 3000) — giữ.
8. **De-id & PII**: de-identification ảnh làm **phía client** (frontend, bắt buộc GĐ1). PII detector + redaction chat input làm ở **backend** (`core/deid_detector.py`, `core/redaction.py` — ticket BE-P1-01/02), KHÔNG ở agent. Agent vẫn enforce safety/guardrails ở output.
9. **Đa ngôn ngữ = Anh/Việt/Pháp** (user chốt 2026-06-18 — **override** spec-phase-1 mục 5/8 "output tiếng Việt 100%", vì dự án có 3 nhóm bác sĩ vi/en/fr). Cơ chế: **backend gửi field `language` (vi/en/fr)** trong request (default `vi`); agent KHÔNG tự đoán (trừ khi quyết định lại). Cài đặt:
   - `core/languages.py`: disclaimer + refusal + fallback + tên ngôn ngữ cho cả 3; `normalize_language` fallback về `vi`.
   - Prompts (`app/prompts/`) viết **instruction bằng tiếng Anh** (meta-language), output-language + disclaimer **inject runtime** theo `language`.
   - `safety.enforce_output(text, language)` / `ensure_disclaimer(text, language)` **language-aware** (append đúng disclaimer ngôn ngữ; chống nhầm — disclaimer EN không bị nhận là đã có disclaimer VN).
   - Forbidden/injection **regex giữ vi+en**; phần chặn chẩn đoán/điều trị cho **tiếng Pháp dựa LLM-judge** của verifier (semantic, mọi ngôn ngữ). Hoàn thiện regex FR + golden set 3 ngôn ngữ ở **AG-P1-04**.

## Guardrails (KHÔNG THƯƠNG LƯỢNG — spec-phase-1 mục 6.3 + 8)

- Mọi output kết thúc bằng **disclaimer** — enforce 2 lớp: (1) system prompt yêu cầu, (2) `core/safety.py` tự append nếu thiếu + log.
- KHÔNG chẩn đoán xác định, KHÔNG khuyến nghị điều trị/thuốc/liều, KHÔNG phủ định kết quả bác sĩ.
- **Verifier node**: kiểm mọi claim có khớp `result_json` không; chặn khẳng định chẩn đoán cuối; đảm bảo disclaimer. Có thể dùng LLM-as-judge structured output.
- Câu hỏi ngoài phạm vi kết quả hiện tại → từ chối lịch sự, lái về kết quả.
- Audit (ở backend) KHÔNG chứa PII — chỉ ghi sự kiện.
- Mọi thay đổi guardrails cần user xác nhận rõ ràng trước.

## Lệnh

```
make setup      # venv + cài deps (WSL: python3)
make dev        # uvicorn hot-reload trên :8001
make lint       # ruff check + format check (CI gate)
make format     # auto-fix
make test       # pytest (test @pytest.mark.llm bị skip)
make test-llm   # LLM test thật (cần MISTRAL_API_KEY; set RUN_LLM_TESTS=1)
make eval       # eval suite — có từ AG-P1-04
make deploy     # Fly.io (flyctl) — có từ P1-DEPLOY
```

- **Môi trường dev = WSL Ubuntu** (Python 3.12.3). Repo trên ổ Windows, truy cập qua `/mnt/d/.../SpineXR-agent`; `.venv` là venv **Linux** (`.venv/bin`). Chạy lệnh: `wsl -d Ubuntu -- bash -lc "cd <path> && make ..."`.
- Makefile auto-detect OS (Linux bootstrap `python3`, Windows `python`). `.gitattributes` ép LF toàn repo.
- Python 3.12 OK (`requires-python >=3.11`); Docker image pin 3.11.

## Quy trình ticket (GĐ1)

- 1 ticket = 1 branch `p1/agent-<id>-mo-ta` = 1 PR. Làm tuần tự theo TICKETS.md; ticket chỉ bắt đầu khi deps đã merge.
- Trước khi code: đọc lại mục spec-phase-1 tương ứng. PR phải pass `make lint` + `make test` (+ `make eval` nếu chạm prompt/graph logic).
- Mâu thuẫn spec ↔ code thực tế backend, hoặc gặp **⚠️ Mở** trong spec → **HỎI USER, không tự quyết**.
- Cập nhật TICKETS.md khi ticket xong; cập nhật CLAUDE.md khi có quyết định/phát hiện mới.

## Conventions (khớp backend)

- ruff: line-length **120**, select `E,F,I,UP`, target py311.
- Comments/docstrings/code + **prompt instructions** tiếng **Anh**; output LLM theo `language` request (**vi/en/fr**, xem QĐ #9).
- pytest `asyncio_mode=auto`; mock `llm_client` trong conftest — KHÔNG gọi LLM thật trong unit tests. Live test đánh dấu `@pytest.mark.llm`, chạy bằng `make test-llm`.
- httpx async + tenacity (3 retry, exponential backoff) cho backend/ai calls; **KHÔNG retry LLM streaming**.
- JSON structured logging + propagate `X-Request-ID` (middleware đã có trong `app/main.py`).
- Prompt files có header `<!-- prompt_version: X.Y -->` — bump khi sửa, tag vào Langfuse trace (field `version`).
- Mọi endpoint agent (trừ `/health`) phải `Depends(verify_service_token)` — [app/api/deps.py](app/api/deps.py).

## Contract dữ liệu giữa các repo (spec-phase-1 mục 6.4)

`result_json` (AI → backend → agent). ✅ **ĐÃ KHÓA ở AI-P1-01** (handoff 2026-06-21) — canonical: `../SpineXR-ai/docs/contract.md`, test `../SpineXR-ai/tests/test_modal_contract.py`. **Đổi contract = đồng bộ 3 bên** (AI `build_result_json` + backend `InferenceCompleteRequest` + agent), đừng đổi một phía. Shape:
```json
{
  "model_version": "yolo11s-p2-2026-05-18",
  "inference_time_ms": 142.0,
  "image_width": 1024,
  "image_height": 2048,
  "detections": [
    {"label": "Disc space narrowing", "label_vn": "Hẹp khoang gian đốt", "label_fr": "Pincement discal",
     "confidence": 0.87, "bbox": {"x1": 120.0, "y1": 880.0, "x2": 410.0, "y2": 980.0}, "vertebra": "Lumbar"}
  ]
}
```
- 7 lesion classes: Osteophytes, Disc space narrowing, Foraminal stenosis, Other lesions, Spondylolysthesis, Surgical implant, Vertebral collapse.
- **AI đã có sẵn `label` (Anh) + `label_vn` + `label_fr`** → khớp đa ngôn ngữ vi/en/fr (QĐ #9).
- Đặc điểm đã khóa: `bbox` là **object** `{x1,y1,x2,y2}` (KHÔNG array); `vertebra` là **vùng thô** Cervical/Thoracic/Lumbar/Sacrum hoặc **`null`** — KHÔNG bao giờ đốt cụ thể "L4-L5" (chia tới đốt không tin cậy từ vị trí Y; ảnh lumbar-only VinDr sẽ sai). **Agent phải xử lý `vertebra=null` + KHÔNG bịa đốt cụ thể** (eval `gs_chat_*_003` đã test). `label` là tên Anh title-case "Disc space narrowing" (không snake_case). Agent **contract-tolerant** (đưa nguyên `result_json` vào prompt dạng DATA).
- SSE event GĐ1 gọn: `token` / `done` / `error` (spec-phase-1 mục 6.4). (GĐ2 mới thêm `tool_call_started/finished`.)

## 3 repo còn lại (cùng thư mục cha)

- **`../SpineXR-backend`** — FastAPI + PG16. GĐ1 dùng luồng ephemeral `/v1/trial/*` (KHÔNG persist). Đọc `../SpineXR-backend/CLAUDE.md` trước khi làm ticket BE-P1-*. Auth backend ĐÃ là JWT thật (spec-agent cũ ghi "stub" là lỗi thời).
- **`../SpineXR-ai`** — Modal GPU, YOLO11s-P2 (`MODEL_VERSION=yolo11s-p2-2026-05-18`). GĐ1 chỉ dùng `/predict` (JSON), KHÔNG Pinecone/`/retrieve/similar` (để GĐ2).
- **`../SpineXR-frontend`** — Next.js App Router. GĐ1: de-id module client (flag `NEXT_PUBLIC_DEIDENTIFY=on`), chặn DICOM, chat in-memory. Mọi API call qua `src/lib/api/*`. `spec.md` nằm ở repo này.

## Gotchas

- `cases.notes` / chat input có thể chứa PII — redact ở backend trước khi sang LLM (GĐ1: `core/redaction.py`, ticket BE-P1-02).
- GĐ1 KHÔNG lưu gì: đừng vô tình persist (spec mục 1.3, 8.2). Agent stateless tuyệt đối.
- Verifier là lý do giữ kiến trúc nhiều node ngay từ GĐ1 — tách *sinh nội dung* khỏi *kiểm chứng* (chốt an toàn y tế).
- Khi đụng **⚠️ Mở** trong spec (tier model Mistral, xử lý chữ in chìm, auth trial, export báo cáo...) → hỏi user, đừng tự quyết.

## Maintaining this guide

Cập nhật file này khi có quyết định kiến trúc mới, phát hiện spec ↔ code lệch nhau, hoặc đổi conventions. Đây là living document.
