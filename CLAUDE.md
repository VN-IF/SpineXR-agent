# CLAUDE.md — spinexr-agent

## Repo này là gì

LLM orchestration service (FastAPI, deploy Modal CPU) cho SpineXR — hệ thống Clinical Decision Support đọc X-quang cột sống. Cung cấp 4 mode: `copilot` (giải thích kết quả YOLO), `reasoning` (phân tích + similar cases + RAG guidelines), `clinical` (chat multi-turn về case), `workflow` (gợi ý triage, suggestion-only).

- **Spec đầy đủ**: [spec-agent.md](spec-agent.md) — source of truth, đọc mục tương ứng TRƯỚC mỗi ticket.
- **Product spec**: `../SpineXR-frontend/spec.md` (mục 4.2 = schema result_json, mục 12 = 7 lesion classes).
- **Tiến độ**: [TICKETS.md](TICKETS.md) — cập nhật khi ticket xong.

## Trạng thái hiện tại (cập nhật 2026-06-13)

- ✅ **AG-01** (scaffold) — app factory, config, /health, auth dep, Makefile, Docker, 7 tests.
- ✅ **AG-02** (LLM client Mistral + Langfuse tracing) — `core/llm_client.py` + `core/tracing.py`, 18 tests pass. Branch `ag/AG-02-llm-client-tracing`.
- ⏭️ Tiếp theo: **AG-03** (backend client + safety core), song song bên backend: **BE-AG-01**, **BE-AG-02**. **AG-90** (CI) nên làm trong tuần 1.

## QUYẾT ĐỊNH QUAN TRỌNG (overrides / corrections so với spec)

1. **LLM provider = Mistral, KHÔNG phải Anthropic** (user quyết định 2026-06-11):
   - `MISTRAL_API_KEY` thay `ANTHROPIC_API_KEY`; SDK `mistralai` (v1.x) gọi trực tiếp — quy tắc KHÔNG LangChain vẫn giữ nguyên (spec mục 11).
   - Model mặc định: `mistral-large-latest` (hỗ trợ function calling + streaming). Đổi model PHẢI chạy `make eval` trước (spec mục 8.1).
   - `core/llm_client.py` (AG-02) giữ abstraction provider — để có thể thêm provider khác sau mà không sửa agents/.
   - Rủi ro cần validate tại AG-12: chất lượng tiếng Việt của Mistral, độ ổn định tool-calling. Langfuse vẫn dùng bình thường (provider-agnostic).
   - **Pin version (AG-02, verified bằng introspection)**: `mistralai>=1.12,<2.0` (KHÔNG dùng 2.x — 2.x đổi public API sang namespace lạ `from mistralai.client import Mistral`; 1.x giữ `from mistralai import Mistral` chuẩn, khớp mọi docs). `langfuse>=4.0,<5.0` (v4 observation-centric: `start_as_current_observation(as_type="generation")`, không còn `start_as_current_generation`).
   - Mistral 1.x API thật: `Mistral(api_key=...)`, `client.chat.complete_async(...)` → `resp.choices[0].message.{content,tool_calls}` + `resp.usage.{prompt_tokens,completion_tokens}`; `client.chat.stream_async(...)` (phải `await`) → async-iter các `CompletionEvent`, mỗi event `.data.choices[0].delta`. `prompt_version` → field `version` của Langfuse generation; `case_id` luôn hash (sha256[:16]), KHÔNG raw.
   - `core/tracing.py` no-op khi thiếu LANGFUSE keys → dev/CI chạy không cần account. `make test-llm` cần MISTRAL_API_KEY; nếu set thêm LANGFUSE_* thì test live phát trace thật để verify thủ công.
   - GDPR: Mistral là công ty EU (data processing EU) — điểm cộng; ghi rõ data flow trong README (AG-92), kiểm tra option zero-retention theo plan.
2. **Backend auth ĐÃ là JWT thật** — spec mục 1.3 nói "auth đang stub" là thông tin CŨ. Không ảnh hưởng agent (chỉ phụ thuộc dependency `get_current_user()`), nhưng đừng code theo giả định stub.
3. **Authz convention của backend** (mọi ticket BE-AG-* phải theo, xem `../SpineXR-backend/CLAUDE.md`): 403 = chặn cấp endpoint (vd non-admin gọi /v1/admin/*); 404 = resource thuộc user khác (không leak ID tồn tại); cross-user access log WARNING.
4. **Callback endpoint thực tế của backend** là `POST /v1/internal/inference/callback` (spec mục 1.2 ghi `/v1/internal/runs/:id/complete` — đã cũ). Token hiện có bên backend: `BACKEND_SERVICE_TOKEN` (backend→Modal), `BACKEND_CALLBACK_TOKEN` (Modal→backend); `AGENT_SERVICE_TOKEN` sẽ thêm ở BE-AG-02.
5. **Port**: agent dev = **8001** (backend chiếm 8000, frontend 3000).
6. **spec-agent.md trong repo là bản KHÔI PHỤC** (2026-06-11): file gốc bị mất khỏi đĩa, nội dung decode lại từ bản bị lỗi encoding. ⚠️ Riêng bảng ✅/❌ mục 7 (tool authorization matrix) là suy luận lại từ mô tả các mode — đối chiếu với bản gốc của user nếu còn.

## Lệnh

```
make setup      # venv + cài deps
make dev        # uvicorn hot-reload trên :8001
make lint       # ruff check + format check (CI gate)
make format     # auto-fix
make test       # pytest (test @pytest.mark.llm bị skip)
make test-llm   # chạy LLM test thật (cần MISTRAL_API_KEY; set RUN_LLM_TESTS=1)
make eval       # eval suite — có từ AG-12
make deploy     # Modal — có từ AG-91
```

- **Môi trường dev = WSL Ubuntu** (Python 3.12.3). Repo nằm trên ổ Windows, truy cập qua `/mnt/d/.../SpineXR-agent`; `.venv` là venv **Linux** (`.venv/bin`, KHÔNG phải `.venv/Scripts`). Chạy `make` trong WSL.
- Makefile auto-detect OS: Linux/WSL bootstrap bằng `python3` (Ubuntu không có alias `python`), Windows bằng `python`; `VENV_BIN` chọn `bin` vs `Scripts` tương ứng. Nếu lỡ tạo venv Windows trên path này → xoá (`.venv`) rồi `make setup` lại trong WSL.
- Python 3.12 OK (`requires-python >=3.11`); Docker image pin 3.11.

## Quy trình ticket

- 1 ticket = 1 branch `ag/AG-XXX-mo-ta-ngan` = 1 PR. Làm tuần tự theo TICKETS.md, KHÔNG nhảy pha; ticket chỉ bắt đầu khi deps đã merge.
- Trước khi code: đọc lại mục spec tương ứng. PR phải pass `make lint` + `make test` (+ `make eval` nếu chạm prompt/agent logic).
- Mâu thuẫn spec ↔ code thực tế backend → **HỎI USER, không tự quyết**.
- Sau mỗi 🏁 milestone: dừng, demo, chờ user xác nhận mới sang pha sau.
- Cập nhật TICKETS.md khi ticket xong; cập nhật CLAUDE.md khi có quyết định/phát hiện mới.

## Conventions (khớp backend)

- ruff: line-length **120**, select `E,F,I,UP`, target py311 (copy nguyên từ backend pyproject).
- Comments/docstrings/code tiếng **Anh**; output LLM tiếng **Việt**.
- pytest `asyncio_mode=auto`; mock `llm_client` + `backend_client` trong conftest — KHÔNG gọi LLM thật trong unit tests.
- httpx async + tenacity (3 retry, exponential backoff) cho backend/ai calls; **KHÔNG retry LLM streaming**.
- JSON structured logging + propagate `X-Request-ID` (middleware đã có trong `app/main.py`).
- Prompt files có header `<!-- prompt_version: X.Y -->` — bump khi sửa, tag vào Langfuse trace.
- Mọi endpoint agent (trừ `/health`) phải `Depends(verify_service_token)` — [app/api/deps.py](app/api/deps.py).

## Ranh giới dữ liệu & guardrails (KHÔNG THƯƠNG LƯỢNG — spec mục 2.2 + 9)

- KHÔNG chẩn đoán xác định, KHÔNG khuyến nghị điều trị/thuốc/liều, KHÔNG phủ định kết quả bác sĩ.
- Mọi output kết thúc bằng disclaimer — enforce 2 lớp: system prompt + `core/safety.py` tự append nếu thiếu.
- KHÔNG tự thay đổi trạng thái case/run; workflow mode chỉ output suggestions, con người quyết.
- KHÔNG đọc thẳng PostgreSQL/S3 — mọi data qua backend internal API (`/v1/internal/agent/*`, case-scope verify ở backend).
- KHÔNG lưu conversation history trong agent — backend gửi full history mỗi lần (agent stateless).
- PII redaction làm ở **BACKEND** (`core/redaction.py`, ticket BE-AG-04), không phải ở agent; `patient_code` → `[MÃ CA]`.
- Tool whitelist per mode enforce trong `tools/registry.py` (bằng code, không chỉ prompt). Limits: 10s/tool, 8 calls/turn, 15 iterations/turn, request tổng 120s.
- Mọi thay đổi guardrails cần user xác nhận rõ ràng trước.

## 3 repo còn lại (cùng thư mục cha)

- **`../SpineXR-backend`** — FastAPI + PG16. Layered nghiêm ngặt: `api/v1/` → `services/` → `core/` + `models/`. SoftDeleteMixin (query phải filter `deleted_at IS NULL`), audit silent-fail qua `core/audit.py`. Đọc `../SpineXR-backend/CLAUDE.md` trước khi làm ticket BE-AG-*.
- **`../SpineXR-ai`** — Modal GPU, YOLO11s-P2 (`MODEL_VERSION=yolo11s-p2-2026-05-18`), Pinecone index ảnh `spinexr-cases-{staging,prod}`. Endpoint `/retrieve/similar` sẽ thêm ở AI-AG-20. RAG guidelines của agent dùng index **RIÊNG** `spinexr-guidelines` — không đụng index ảnh.
- **`../SpineXR-frontend`** — Next.js App Router. Mọi API call qua `src/lib/api/*` (không fetch trực tiếp trong component); toast + error handling toàn cục đã có sẵn. `spec.md` (product spec) nằm ở repo này.

## Gotchas

- `inference_runs.result_json`: `model_version` + `detections[]` gồm `label`, `label_vn`, `confidence`, `bbox`, `vertebra` (spec.md mục 4.2). 7 lesion classes: Osteophytes, Disc space narrowing, Foraminal stenosis, Other lesions, Spondylolysthesis, Surgical implant, Vertebral collapse.
- `cases.notes` có thể chứa PII — không bao giờ đưa raw sang LLM.
- Copilot stateless vẫn phải tạo `agent_session` + 2 messages trong DB (spec mục 6 ghi chú) — mọi output LLM phải có vết.
- SSE event chuẩn: `token` / `tool_call_started` / `tool_call_finished` / `done` / `error` (spec mục 5.1) — backend proxy nguyên vẹn về frontend.
- AG-22: corpus guidelines do USER cung cấp — hỏi trước khi crawl bất kỳ nguồn nào (license).
- Tool errors trả message có cấu trúc cho LLM — không raise nguyên stack trace vào prompt (AG-21 AC).

## Maintaining this guide

Cập nhật file này khi có quyết định kiến trúc mới, phát hiện spec ↔ code lệch nhau, hoặc đổi conventions. Đây là living document.
