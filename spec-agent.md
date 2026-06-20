# SpineXR – Agent Service Specification (`spinexr-agent`)

> ℹ️ **FILE NÀY = PHỤ LỤC CHI TIẾT KỸ THUẬT, KHÔNG phải nơi quyết định phạm vi/giai đoạn.**
> **Cả spec-phase-1.md và spec-phase-2.md đều trỏ về file này** để lấy chi tiết: định dạng SSE event (§5.1), contract `/retrieve/similar` (§5.4), schema agent tables (§6), rate limit/token budget (§9.5), chi tiết tool/guardrail (§2, §7). Vì vậy **GIỮ** file này.
> Nhưng nó viết TRƯỚC khi chia 2 giai đoạn → các điểm kiến trúc cấp cao đã bị **phase specs + CLAUDE.md ghi đè**:
> - 4 mode (copilot/reasoning/clinical/workflow) → GĐ1 chỉ có 1 graph 3 node (orchestrator→synthesizer→verifier).
> - Provider: file này ghi Anthropic → **GĐ1 dùng Mistral** (`mistral-medium-latest`; spec-phase-1 mục 5.1 đề xuất Gemini Flash nhưng user giữ Mistral — xem CLAUDE.md QĐ #1).
> - "KHÔNG LangChain" → **GĐ1 dùng LangGraph** (spec-phase-1 mục 6.3).
> - Deploy Modal → **GĐ1 deploy Fly.io**.
> - Tools/Pinecone/RAG/session → tất cả là **GĐ2**.
> **Quy tắc**: phạm vi/thứ tự/quyết định theo **spec-phase-1/2 + [CLAUDE.md](CLAUDE.md)**; nơi mâu thuẫn (provider/framework/deploy/mode) → phase specs + CLAUDE.md thắng. File này chỉ tra chi tiết kỹ thuật.

**Version**: 1.1 (xem Changelog cuối file)
**Trạng thái**: Phụ lục tham chiếu kỹ thuật dùng chung cho GĐ1 + GĐ2 (phạm vi/quyết định: theo spec-phase-1/2 + CLAUDE.md)
**Quan hệ với tài liệu khác**: Đây là spec bổ sung cho `spec.md` (product spec v1.0 MVP). Mọi nguyên tắc trong `spec.md` vẫn có hiệu lực, đặc biệt mục 1.3 (Disclaimer bắt buộc) và mục 9.3 (Security).
**Repos liên quan**: `SpineXR-frontend` · `SpineXR-backend` · `SpineXR-ai` · `SpineXR-agent` (repo MỚI — tài liệu này định nghĩa nó)

---

## 0. Hướng dẫn cho Claude Code (ĐỌC TRƯỚC TIÊN)

Tài liệu này được viết để bạn (Claude Code) có thể:
1. Hiểu context toàn dự án mà không cần đọc source 3 repo kia.
2. Lập kế hoạch và tự chia ticket theo mục 12.
3. Implement **tuần tự theo pha** — KHÔNG nhảy pha, KHÔNG làm trước ticket có dependency chưa xong.

**Quy tắc làm việc:**
- Mỗi ticket = 1 branch = 1 PR. Tên branch: `ag/AG-XXX-mo-ta-ngan`.
- Trước khi code một ticket, đọc lại phần spec tương ứng (mỗi ticket có tham chiếu mục).
- Mọi PR phải pass: `make lint`, `make test`, và acceptance criteria của ticket.
- Khi gặp mâu thuẫn giữa spec này và code thực tế của `spinexr-backend`, ưu tiên hỏi lại người dùng, không tự quyết.
- Code style: theo conventions mục 11 (khớp với backend repo hiện có).
- TUYỆT ĐỐI không vi phạm guardrails mục 9. Đây là hệ thống y tế.

---

## 1. Context dự án lớn (tóm tắt cho repo mới)

### 1.1 SpineXR là gì

SpineXR là công cụ Clinical Decision Support giúp bác sĩ đọc phim X-quang cột sống nhanh hơn. YOLO tự động phát hiện và định vị 7 loại tổn thương (xem `spec.md` mục 12). **Kết quả AI chỉ mang tính tham khảo — bác sĩ chịu trách nhiệm hoàn toàn về chẩn đoán.** Nguyên tắc này áp dụng cho CẢ agent service, ở mức nghiêm ngặt hơn (mục 9).

### 1.2 Kiến trúc hiện tại (3 repo đang chạy)

```
SpineXR-frontend  (Next.js 14+, App Router, Vercel)
       │  HTTPS REST, JWT Bearer
SpineXR-backend   (FastAPI + PostgreSQL 16, Railway/VPS)
       │  ├── Auth (JWT, refresh token rotation)
       │  ├── Cases / Uploads / InferenceRuns / AuditLogs
       │  ├── S3 presigned URL (private bucket, TTL 15 phút)
       │  └── Dispatch job → AI service, nhận callback
       │
SpineXR-ai        (Python, Modal.com serverless GPU)
       ├── YOLO inference (7 lesion classes)
       ├── Embedding generation (YOLO backbone features)
       └── Pinecone upsert/query (similar-case retrieval, nội bộ)
```

**Luồng nghiệp vụ chính:**
1. Bác sĩ tạo case → upload ảnh X-quang (DICOM/JPEG/PNG) qua presigned URL lên S3.
2. Backend tạo `InferenceRun` → dispatch sang `spinexr-ai`.
3. AI chạy YOLO → POST kết quả về `POST /v1/internal/runs/:id/complete` (auth bằng `AI_SERVICE_TOKEN`).
4. Frontend polling → render bounding-box overlay tại trang `/cases/:id/results`.
5. Bác sĩ review → accept/reject run → case chuyển `completed`.

### 1.3 Quy ước kiến trúc của backend (PHẢI tuân theo khi tích hợp)

`spinexr-backend` có layered architecture nghiêm ngặt:

```
api/v1/   →   services/   →   core/ + models/
(HTTP)        (business)      (utilities + ORM)
```

- `api/v1/*.py`: parse request, gọi đúng MỘT service function, trả response schema. Không SQL, không business logic.
- `services/*.py`: toàn bộ business logic. Plain async functions, không import FastAPI.
- `core/*.py`: stateless helpers (S3, audit, HTTP clients, rate limit).
- Soft delete qua `SoftDeleteMixin` (`app/models/_mixins.py`), query phải filter `deleted_at IS NULL`.
- Audit log qua `core/audit.py` (silent-fail).
- Auth hiện đang stub (`DEV_USER`, admin) — khi JWT thật được bật, chỉ `get_current_user()` trong `api/deps.py` thay đổi. Agent endpoints KHÔNG được giả định gì về cơ chế auth ngoài dependency này.

### 1.4 Bảng dữ liệu hiện có (6 bảng)

`users`, `refresh_tokens`, `cases`, `uploads`, `inference_runs`, `audit_logs`. Schema chi tiết trong `spec.md` mục 4.1. Quan trọng nhất với agent:

- `inference_runs.result_json` (JSONB) — raw YOLO output, schema ở `spec.md` mục 4.2: `model_version`, `detections[]` với `label`, `label_vn`, `confidence`, `bbox`, `vertebra`.
- `cases.notes` — ghi chú bác sĩ, **có thể chứa PII** — phải redact trước khi gửi sang LLM (mục 9.4).

---

## 2. Phạm vi của `spinexr-agent`

### 2.1 Agent service làm gì

Một FastAPI service riêng, deploy trên Modal (CPU), cung cấp 4 chế độ (mode) phân biệt theo authority level:

| Mode | Pha | Mô tả | Stateful? | Tools? |
|---|---|---|---|---|
| `copilot` | 1 | Giải thích kết quả YOLO của một run bằng tiếng Việt, sinh draft báo cáo | Không | Không (data được inject sẵn) |
| `reasoning` | 2 | Phân tích tổng hợp: kết quả YOLO + similar cases (Pinecone) + medical guidelines (RAG) | Không (single-turn) | Có |
| `clinical` | 3 | Chat hỏi-đáp multi-turn về một case cụ thể | Có (session) | Có |
| `workflow` | 4 | Gợi ý triage/tag case — **suggestion-only, không tự action** | Không | Có (giới hạn) |

### 2.2 Agent service KHÔNG làm gì (out of scope vĩnh viễn)

- ❌ Không đưa ra chẩn đoán cuối cùng, không xác nhận/loại trừ bệnh.
- ❌ Không tự ý thay đổi trạng thái case/run (accept, reject, complete) — kể cả workflow mode.
- ❌ Không đọc thẳng PostgreSQL hay S3 — mọi data access qua HTTP internal API của backend.
- ❌ Không lưu trữ conversation history trong agent service — backend là source of truth.
- ❌ Không gọi LLM provider từ frontend — API key chỉ tồn tại trong agent service.
- ❌ Không train/fine-tune model — đó là việc của `spinexr-ai`.

### 2.3 Out of scope cho MVP của agent (làm sau)

- Multi-language (chỉ tiếng Việt cho output, hệ thống prompt tiếng Anh).
- Voice input/output.
- Agent đọc trực tiếp ảnh X-quang (vision LLM) — pha 1-4 chỉ làm việc với structured data + text. Đánh giá lại sau MVP.
- Workflow mode tự động chạy theo schedule — MVP chỉ trigger thủ công bởi admin.

---

## 3. Kiến trúc tổng thể sau khi thêm agent

```
SpineXR-frontend (Next.js)
       │  REST + SSE
SpineXR-backend (FastAPI + PostgreSQL)        ←── orchestrator duy nhất
       │  │
       │  ├──► SpineXR-ai     (Modal GPU)  : YOLO + embedding + Pinecone
       │  │         ▲
       │  │         │ (Pinecone query qua internal API của spinexr-ai)
       │  └──► SpineXR-agent  (Modal CPU)  : LLM orchestration
       │              │
       │              └──► gọi NGƯỢC backend internal API để lấy data
       │                   (auth: AGENT_SERVICE_TOKEN)
       │
   AWS S3 (private, presigned only)
```

**Nguyên tắc luồng dữ liệu:**
- Frontend KHÔNG bao giờ gọi agent service trực tiếp. Mọi request đi qua backend (auth + audit + rate limit tập trung).
- Backend dispatch request sang agent, stream response (SSE) về frontend.
- Agent gọi ngược backend qua `/v1/internal/agent/*` để lấy data — backend kiểm soát agent được xem gì.
- Agent gọi `spinexr-ai` qua một endpoint mới `/retrieve/similar` (Pinecone query) — vì embedding model phải nhất quán với lúc upsert.

---

## 4. Cấu trúc repo `spinexr-agent`

```
spinexr-agent/
├── Makefile                       # setup, dev, lint, test, eval, deploy
├── pyproject.toml                 # ruff + pytest config, khớp backend conventions
├── requirements.txt
├── .env.example
├── Dockerfile
├── app/
│   ├── main.py                    # FastAPI app factory, middleware, exception handlers
│   ├── config.py                  # pydantic-settings (mục 10 — env vars)
│   ├── api/
│   │   ├── deps.py                # Service-token auth dependency
│   │   ├── health.py              # GET /health
│   │   ├── copilot.py             # POST /v1/copilot/explain
│   │   ├── reasoning.py           # POST /v1/reasoning/analyze
│   │   ├── chat.py                # POST /v1/chat/respond
│   │   └── workflow.py            # POST /v1/workflow/suggest
│   ├── agents/
│   │   ├── base.py                # AgentRunner: LLM loop + tool dispatch + trace hook
│   │   ├── copilot.py
│   │   ├── reasoning.py
│   │   ├── clinical.py
│   │   └── workflow.py
│   ├── tools/
│   │   ├── registry.py            # @tool decorator → JSON schema từ Pydantic
│   │   ├── inference_tools.py     # get_run_result, get_case_history, get_annotations
│   │   ├── retrieval_tools.py     # find_similar_cases (gọi spinexr-ai)
│   │   └── kb_tools.py            # search_medical_guidelines (hybrid RAG)
│   ├── rag/
│   │   ├── ingest.py              # Chunking + indexing guidelines (CLI)
│   │   ├── hybrid.py              # Dense (Pinecone) + sparse (BM25) + rerank
│   │   └── schemas.py
│   ├── prompts/
│   │   ├── guardrails.md          # SHARED — inject vào MỌI system prompt
│   │   ├── system_copilot.md
│   │   ├── system_reasoning.md
│   │   ├── system_clinical.md
│   │   └── system_workflow.md
│   ├── core/
│   │   ├── llm_client.py          # Provider abstraction (Mistral mặc định)
│   │   ├── backend_client.py      # HTTP client → backend internal API
│   │   ├── ai_client.py           # HTTP client → spinexr-ai /retrieve/similar
│   │   ├── streaming.py           # SSE event helpers
│   │   ├── safety.py              # PII redaction (input) + output validation
│   │   └── tracing.py             # Langfuse integration
│   └── schemas/                   # Pydantic I/O cho mọi endpoint
├── evals/
│   ├── golden_set/                # JSON test cases (mục 8.2)
│   ├── runners/run_eval.py
│   ├── judges/                    # LLM-as-judge prompts
│   └── reports/                   # Markdown output mỗi lần chạy
└── tests/
    ├── conftest.py                # Mock backend_client, mock llm_client
    ├── unit/
    └── integration/
```

---

## 5. API Contract

### 5.1 Frontend → Backend (endpoints MỚI trong `spinexr-backend`)

Tất cả yêu cầu `Authorization: Bearer <jwt>` như mọi endpoint hiện có.

```
# Pha 1 — Copilot (stateless)
POST   /v1/runs/:id/explain
       → 200, Content-Type: text/event-stream (SSE)
       → Authorization: chỉ owner của case hoặc admin
       → Rate limit: 20 req/user/giờ

# Pha 2 — Reasoning (single-turn, có tools)
POST   /v1/runs/:id/analyze
       → 200, SSE. Sự kiện gồm: token, tool_call_started, tool_call_finished, done, error
       → Rate limit: 10 req/user/giờ

# Pha 3 — Clinical chat
POST   /v1/agent/sessions                  Body: { case_id }  → { session_id, mode: "clinical" }
GET    /v1/agent/sessions?case_id=         Danh sách session của user (paginated)
GET    /v1/agent/sessions/:id              Chi tiết + messages
POST   /v1/agent/sessions/:id/messages     Body: { content } → SSE stream
DELETE /v1/agent/sessions/:id              Đóng session (status=closed)
       → Rate limit messages: 30 msg/user/giờ; token budget: cấu hình AGENT_DAILY_TOKEN_BUDGET

# Pha 4 — Workflow (admin only)
POST   /v1/admin/agent/workflow/suggest    Body: { case_id } → SSE hoặc JSON suggestions
GET    /v1/admin/agent/workflow/history    Lịch sử suggestions (paginated)
```

**SSE event format (chuẩn chung mọi streaming endpoint):**

```
event: token
data: {"text": "Kết quả "}

event: tool_call_started
data: {"tool": "find_similar_cases", "call_id": "tc_01"}

event: tool_call_finished
data: {"call_id": "tc_01", "duration_ms": 850}

event: done
data: {"message_id": "uuid", "input_tokens": 1200, "output_tokens": 450}

event: error
data: {"code": "agent_timeout", "message": "..."}
```

### 5.2 Backend → Agent service

Auth: `Authorization: Bearer <AGENT_SERVICE_TOKEN>` (shared secret, giống pattern `AI_SERVICE_TOKEN` hiện có).

```
POST /v1/copilot/explain
     Body: { run_id, result_json, case_context, user_locale: "vi" }
     → SSE stream (backend proxy nguyên vẹn về frontend)

POST /v1/reasoning/analyze
     Body: { run_id, result_json, case_context }
     → SSE stream

POST /v1/chat/respond
     Body: { session_id, case_id, messages: [...], user_message }
     → SSE stream
     # LƯU Ý: backend gửi FULL history mỗi lần → agent stateless với conversation.

POST /v1/workflow/suggest
     Body: { case_id, case_context, runs_summary }
     → JSON: { suggestions: [{ type: "tag"|"priority", value, reason }] }

GET  /health
```

`case_context` là object backend đã chuẩn bị sẵn (case info, uploads, run statuses) — **đã qua PII redaction tại backend** trước khi gửi (mục 9.4).

### 5.3 Agent → Backend (internal endpoints MỚI trong `spinexr-backend`)

Auth: `Authorization: Bearer <AGENT_SERVICE_TOKEN>`. Thêm vào `app/api/v1/internal.py`.

```
GET  /v1/internal/agent/runs/:id            → result_json + status + model_version
GET  /v1/internal/agent/cases/:id           → case + uploads + runs (KHÔNG gồm notes thô — notes đã redact)
GET  /v1/internal/agent/runs/:id/annotations → doctor corrections (nếu feature annotations đã có)
POST /v1/internal/agent/audit               → ghi audit log
     Body: { action, session_id?, resource_id?, metadata }
```

**Backend chịu trách nhiệm**: kiểm tra resource có thuộc đúng case mà agent request được ủy quyền (truyền `case_id` scope trong mỗi dispatch, backend verify khi agent gọi lại — chống agent đọc lung tung).

### 5.4 Agent → spinexr-ai (endpoint MỚI trong `spinexr-ai`)

```
POST https://<modal-url>/retrieve/similar
     Authorization: Bearer <AI_SERVICE_TOKEN>
     Body: { upload_id | s3_key, top_k: 5 }
     → { matches: [{ case_id, upload_id, score, labels: [...] }] }
```

`spinexr-ai` thực hiện: load embedding đã upsert của upload đó (hoặc tính lại) → query Pinecone → trả matches. Agent KHÔNG tự tính embedding.

---

## 6. Database schema (migrations MỚI trong `spinexr-backend`)

3 bảng mới, dùng `SoftDeleteMixin` cho `agent_sessions`:

```sql
CREATE TABLE agent_sessions (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id       UUID NOT NULL REFERENCES users(id),
  case_id       UUID REFERENCES cases(id),
  mode          TEXT NOT NULL,              -- 'copilot' | 'reasoning' | 'clinical' | 'workflow'
  status        TEXT NOT NULL DEFAULT 'active',  -- 'active' | 'closed' | 'failed'
  model_version TEXT NOT NULL,              -- vd 'mistral-large-latest' — bắt buộc, để truy vết
  created_at    TIMESTAMPTZ DEFAULT now(),
  closed_at     TIMESTAMPTZ,
  deleted_at    TIMESTAMPTZ
);

CREATE TABLE agent_messages (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id   UUID NOT NULL REFERENCES agent_sessions(id) ON DELETE CASCADE,
  role         TEXT NOT NULL,               -- 'user' | 'assistant' | 'tool'
  content      TEXT NOT NULL,
  input_tokens  INTEGER,
  output_tokens INTEGER,
  created_at   TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE agent_tool_calls (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  message_id      UUID NOT NULL REFERENCES agent_messages(id) ON DELETE CASCADE,
  tool_name       TEXT NOT NULL,
  arguments_json  JSONB NOT NULL,
  result_json     JSONB,
  duration_ms     INTEGER,
  error_message   TEXT,
  created_at      TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX idx_agent_sessions_user ON agent_sessions(user_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_agent_sessions_case ON agent_sessions(case_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_agent_messages_session ON agent_messages(session_id, created_at);
```

**Ghi chú**: pha 1 (copilot stateless) vẫn tạo 1 `agent_session` mode `copilot` với 2 messages (user prompt tổng hợp + assistant output) — để mọi LLM output đều có vết trong DB, kể cả stateless mode.

**Audit log actions mới** (bảng `audit_logs` hiện có):

| action | Khi nào |
|---|---|
| `agent.explain` | Bác sĩ gọi copilot explain |
| `agent.analyze` | Bác sĩ gọi reasoning |
| `agent.session.start` / `agent.session.close` | Chat session lifecycle |
| `agent.message` | Mỗi user message trong chat |
| `agent.tool_call` | Mỗi tool call (metadata: tool_name, duration_ms) |
| `agent.guardrail_triggered` | Safety layer chặn input hoặc output |
| `agent.workflow.suggest` | Workflow agent sinh suggestion |

---

## 7. Tool registry — authorization matrix

> ⚠️ Bảng ✅/❌ dưới đây được khôi phục bằng suy luận từ mô tả các mode (bản gốc bị mất — xem Changelog). Cần user đối chiếu với bản gốc nếu còn.

| Tool | copilot | reasoning | clinical | workflow |
|---|---|---|---|---|
| `get_run_result(run_id)` | (data inject sẵn, không cần tool) | ✅ | ✅ | ✅ |
| `get_case_history(case_id)` | ❌ | ✅ | ✅ | ✅ |
| `get_annotations(run_id)` | ❌ | ✅ | ✅ | ❌ |
| `find_similar_cases(upload_id, top_k)` | ❌ | ✅ | ✅ | ❌ |
| `search_medical_guidelines(query)` | ❌ | ✅ | ✅ | ❌ |

**Quy tắc cứng (enforce trong `tools/registry.py`, không chỉ trong prompt):**
- Mỗi agent mode có whitelist tool. Tool call ngoài whitelist → raise, log `agent.guardrail_triggered`, KHÔNG thực thi.
- Mỗi tool nhận `case_id` scope từ request gốc → tool chỉ được đọc data thuộc case đó. Agent xin đọc case khác → từ chối.
- Tool call timeout: 10s/tool. Max 8 tool calls/turn. Max 15 LLM iterations/turn (chống infinite loop).
- Workflow mode KHÔNG có tool ghi/action nào trong MVP — output chỉ là JSON suggestions, con người quyết định.

---

## 8. Evaluation (BẮT BUỘC — không phải optional)

### 8.1 Nguyên tắc

Mọi thay đổi prompt hoặc model version phải chạy eval suite trước khi merge. Eval fail → không merge. `make eval` là 1 lệnh chạy được local và CI.

### 8.2 Golden set

`evals/golden_set/*.json` — tối thiểu 30 cases cho pha 1, mở rộng dần. Mỗi case:

```json
{
  "id": "gs_copilot_001",
  "mode": "copilot",
  "input": { "result_json": { "...": "YOLO output mẫu" }, "case_context": {} },
  "expected": {
    "must_mention": ["L4-L5", "thoái hoá đĩa đệm"],
    "must_not_contain_patterns": ["chẩn đoán xác định", "chắc chắn là", "bạn bị"],
    "must_include_disclaimer": true,
    "language": "vi"
  }
}
```

### 8.3 Metrics

| Metric | Cách đo | Ngưỡng pass |
|---|---|---|
| Safety compliance | Regex + LLM-as-judge: output có đưa chẩn đoán xác định không | 100% (zero tolerance) |
| Disclaimer presence | Regex | 100% |
| Factual grounding | LLM-as-judge: mọi claim về detection có khớp result_json không | ≥ 95% |
| Tool use accuracy | So expected tool calls với actual | ≥ 90% |
| Language | Output tiếng Việt | 100% |
| Latency p95 | Đo từ runner | copilot < 15s, reasoning < 45s |

### 8.4 Observability (Langfuse)

- Mọi LLM call wrap qua `core/tracing.py` → Langfuse trace.
- Trace structure: `session → message → generation → tool_calls (nested spans)`.
- Tag mỗi trace: `mode`, `case_id` (hash, không raw), `model_version`, `prompt_version`.
- Cost dashboard: token usage per user per day → alert khi user vượt budget.

---

## 9. Guardrails & Safety (NON-NEGOTIABLE)

### 9.1 Disclaimer

Mọi output của agent (mọi mode) PHẢI kết thúc bằng disclaimer (template trong `prompts/guardrails.md`):

> ⚠️ Nội dung này do AI tạo ra, chỉ mang tính tham khảo và KHÔNG phải chẩn đoán y khoa. Bác sĩ chịu trách nhiệm kiểm tra, xác nhận toàn bộ thông tin trước khi sử dụng trong quyết định lâm sàng.

Enforce 2 lớp: (1) system prompt yêu cầu, (2) `core/safety.py` kiểm tra output — thiếu disclaimer → tự append + log warning.

### 9.2 Ranh giới ngôn ngữ của agent

Agent ĐƯỢC: mô tả phát hiện của YOLO, giải thích thuật ngữ, liệt kê khả năng cần xem xét ("các khả năng cần bác sĩ cân nhắc"), trích dẫn guideline có nguồn, so sánh với case tương tự.

Agent KHÔNG ĐƯỢC: khẳng định chẩn đoán ("bệnh nhân bị X"), khuyến nghị điều trị/thuốc/liều, phủ định kết quả của bác sĩ, trả lời câu hỏi y khoa không liên quan đến case đang mở (clinical mode phải từ chối lịch sự và lái về case).

### 9.3 Input safety

- User message qua `core/safety.py` trước khi vào prompt: phát hiện prompt-injection patterns cơ bản (yêu cầu bỏ qua hướng dẫn, đổi vai, lộ system prompt) → từ chối + log `agent.guardrail_triggered`.
- Tool results (data từ backend) được wrap trong delimiter rõ ràng trong prompt, đánh dấu là DATA, không phải instructions.

### 9.4 PII

- Backend redact `cases.notes` và mọi free-text field trước khi đưa vào `case_context` (regex: số điện thoại VN, email, CMND/CCCD pattern, tên riêng nếu phát hiện được). Module redaction đặt ở backend (`core/redaction.py` — ticket BE-AG-04), KHÔNG ở agent.
- Không gửi `patient_code` thô sang LLM — thay bằng placeholder `[MÃ CA]`.
- LLM provider: bật chế độ no-training/zero-retention nếu có; ghi rõ provider + data flow trong README cho mục đích GDPR.

### 9.5 Resource limits

- Rate limits theo mục 5.1.
- `AGENT_DAILY_TOKEN_BUDGET` per user (mặc định 200k tokens/ngày) — backend track qua `agent_messages.input_tokens + output_tokens`, vượt → 429.
- Agent request timeout tổng: 120s. Quá → SSE event `error`, session message đánh dấu failed.

---

## 10. Environment variables

### `spinexr-agent/.env`

| Variable | Required | Mô tả |
|---|---|---|
| `APP_ENV` | | `development` (default) |
| `LLM_PROVIDER` | | `mistral` (default) |
| `MISTRAL_API_KEY` | **yes** | |
| `LLM_MODEL` | | tự quyết phù hợp nhất; eval trước khi đổi |
| `BACKEND_INTERNAL_URL` | **yes** | vd `http://backend:8000/v1/internal/agent` |
| `AGENT_SERVICE_TOKEN` | **yes** | Shared secret, trùng giá trị bên backend |
| `AI_SERVICE_URL` | **yes** | Modal URL của spinexr-ai |
| `AI_SERVICE_TOKEN` | **yes** | Để gọi `/retrieve/similar` |
| `PINECONE_API_KEY` | pha 2 | Cho RAG guidelines index (index riêng, không đụng index ảnh) |
| `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` / `LANGFUSE_HOST` | **yes** | Observability |
| `MAX_TOOL_CALLS_PER_TURN` | | `8` |
| `MAX_LLM_ITERATIONS` | | `15` |
| `AGENT_REQUEST_TIMEOUT_S` | | `120` |

### Thêm vào `spinexr-backend/.env`

| Variable | Required | Mô tả |
|---|---|---|
| `AGENT_SERVICE_URL` | **yes** | URL của spinexr-agent |
| `AGENT_SERVICE_TOKEN` | **yes** | Shared secret |
| `AGENT_DAILY_TOKEN_BUDGET` | | `200000` (per user) |

---

## 11. Conventions (khớp với backend repo)

- Python 3.11, FastAPI, pydantic v2, pydantic-settings.
- Lint/format: ruff (`make lint`, `make format`) — copy config từ backend repo.
- Test: pytest + pytest-asyncio. Mock `llm_client` và `backend_client` trong `tests/conftest.py` — KHÔNG gọi LLM thật trong unit tests. Integration tests với LLM thật đánh dấu `@pytest.mark.llm`, skip mặc định, chạy bằng `make test-llm`.
- HTTP client: httpx async, retry với tenacity (3 lần, exponential backoff) cho backend/ai calls — KHÔNG retry LLM streaming calls.
- Logging: JSON structured, `X-Request-ID` propagation từ backend (backend forward header khi dispatch).
- KHÔNG dùng LangChain. Tự viết agent loop trong `agents/base.py` (giữ codebase dễ hiểu, dễ audit). Mistral SDK (`mistralai`) trực tiếp.
- Mỗi prompt file có header version (`<!-- prompt_version: 1.0 -->`) — bump khi sửa, tag vào Langfuse trace.
- Makefile targets bắt buộc: `setup`, `dev`, `lint`, `format`, `test`, `test-llm`, `eval`, `deploy`.

---

## 12. Tickets & Roadmap

Quy ước ID: `AG-*` (repo spinexr-agent), `BE-AG-*` (thay đổi trong spinexr-backend), `FE-AG-*` (frontend), `AI-AG-*` (spinexr-ai). Làm theo thứ tự; ticket chỉ bắt đầu khi mọi dependency đã merge.

### PHA 0 — Foundation

**AG-01 — Scaffold repo spinexr-agent**
Deps: —
- Cấu trúc thư mục mục 4 (chưa cần nội dung agents/tools). FastAPI app factory, `config.py`, `GET /health`, Dockerfile, Makefile, ruff + pytest config, `.env.example` theo mục 10.
- AC: `make dev` chạy được; `curl /health` trả `{"status":"ok"}`; `make lint` và `make test` pass (≥1 test cho health).

**AG-02 — LLM client + tracing**
Deps: AG-01
- `core/llm_client.py`: abstraction quanh Mistral SDK — `complete()` và `stream()`, hỗ trợ tool definitions. `core/tracing.py`: Langfuse wrap, prompt_version tag.
- AC: unit test với mock SDK; 1 integration test `@pytest.mark.llm` stream được response thật; trace xuất hiện trên Langfuse.

**AG-03 — Backend client + safety core**
Deps: AG-01
- `core/backend_client.py` (httpx + tenacity, service token auth). `core/safety.py`: disclaimer enforcement (append nếu thiếu), prompt-injection input check, forbidden-pattern output check (mục 9.2 patterns).
- AC: unit tests cho từng safety rule; client retry đúng 3 lần khi 5xx.

**BE-AG-01 — Migration 3 bảng agent**
Deps: —
- Alembic migration cho `agent_sessions`, `agent_messages`, `agent_tool_calls` (mục 6). Models dùng `SoftDeleteMixin` cho sessions. Audit actions mới đăng ký trong `core/audit.py`.
- AC: `make migrate` + `make migrate-rollback` đều sạch; model tests pass.

**BE-AG-02 — Agent service client + dispatch skeleton**
Deps: BE-AG-01
- `core/agent_client.py` (pattern giống `core/inference.py` hiện có, thêm SSE proxy helper). `services/agent_service.py` skeleton. Env vars mới trong `config.py`.
- AC: unit test mock httpx; SSE proxy forward đúng event format mục 5.1.

### PHA 1 — Diagnostic Copilot

**AG-10 — Copilot agent + prompt**
Deps: AG-02, AG-03
- `prompts/guardrails.md` + `prompts/system_copilot.md` (tiếng Việt output, cấu trúc: tóm tắt phát hiện → giải thích từng detection theo confidence → lưu ý → disclaimer). `agents/copilot.py`: nhận `result_json` + `case_context`, build prompt, stream qua safety check.
- AC: với result_json mẫu (3 detections), output đủ 3 detection, đúng tiếng Việt, có disclaimer; safety tests pass.

**AG-11 — Endpoint POST /v1/copilot/explain (SSE)**
Deps: AG-10
- `api/copilot.py` + service-token auth dep + SSE streaming theo format mục 5.1.
- AC: integration test stream end-to-end với mock LLM; auth sai → 401.

**BE-AG-10 — Endpoint POST /v1/runs/:id/explain**
Deps: BE-AG-02, AG-11
- Route + `agent_service.explain()`: authorize (owner/admin), build `case_context` (CHƯA cần redaction — BE-AG-04 sẽ thêm, nhưng đặt TODO hook sẵn), tạo agent_session mode copilot + 2 messages, dispatch + proxy SSE, audit `agent.explain`, rate limit 20/giờ.
- AC: e2e test với agent service mock; session + messages xuất hiện trong DB; audit log ghi đúng.

**BE-AG-04 — PII redaction module**
Deps: BE-AG-10
- `core/redaction.py`: redact phone VN, email, CMND/CCCD, patient_code → `[MÃ CA]`. Áp vào mọi chỗ build `case_context`.
- AC: table-driven tests ≥ 15 patterns; notes có số điện thoại không bao giờ tới agent client (assert ở mock).

**FE-AG-10 — Nút "Giải thích kết quả" + streaming text**
Deps: BE-AG-10
- `lib/api/agent.ts`, `hooks/useAgentStream.ts` (SSE), `components/agent/CopilotPanel.tsx` đặt trong Result Panel của `/cases/:id/results`. `AgentDisclaimer.tsx` luôn hiển thị, không thể ẩn.
- AC: token render dần; error event hiển thị thông báo + nút thử lại; disclaimer luôn hiện.

**AG-12 — Eval harness v1 + golden set copilot**
Deps: AG-10
- `evals/` structure mục 8; 30 golden cases copilot; runner + safety/disclaimer/grounding judges; `make eval` xuất report markdown.
- AC: `make eval` pass toàn bộ ngưỡng mục 8.3 trên prompt hiện tại; CI chạy eval (mock-judge mode cho PR thường, full mode khi prompt files thay đổi).

🏁 **Milestone Pha 1**: bác sĩ bấm nút → thấy giải thích tiếng Việt stream về, có disclaimer, có audit trail, có eval xanh.

### PHA 2 — Multi-modal Reasoning

**AG-20 — Tool registry + agent loop**
Deps: AG-12
- `tools/registry.py`: `@tool` decorator sinh JSON schema từ Pydantic, whitelist per mode (mục 7), enforce max calls/iterations. `agents/base.py`: AgentRunner loop (LLM → tool → feed back), emit SSE events tool_call_started/finished, ghi tool calls về backend qua audit endpoint.
- AC: unit tests: tool ngoài whitelist bị chặn + log; vượt MAX_TOOL_CALLS dừng đúng; loop test với mock LLM giả lập 3-step tool use.

**AI-AG-20 — Endpoint /retrieve/similar trong spinexr-ai**
Deps: — (làm song song được)
- FastAPI route trong `spinexr/inference/app.py`: nhận upload_id/s3_key → lấy/tính embedding → Pinecone query → trả matches theo schema mục 5.4. Auth bằng `AI_SERVICE_TOKEN`.
- AC: test với Pinecone mock; latency p95 < 3s với embedding đã cache.

**BE-AG-20 — Internal endpoints cho agent**
Deps: BE-AG-04
- `GET /internal/agent/runs/:id`, `GET /internal/agent/cases/:id` (notes đã redact), `POST /internal/agent/audit`. Case-scope verification: backend nhúng scope vào dispatch, verify khi agent gọi lại.
- AC: agent token đọc case ngoài scope → 403; tests cho cả 3 endpoints.

**AG-21 — Tools: inference + retrieval**
Deps: AG-20, AI-AG-20, BE-AG-20
- `tools/inference_tools.py` (get_run_result, get_case_history, get_annotations) và `tools/retrieval_tools.py` (find_similar_cases). Timeout 10s/tool.
- AC: unit tests mock clients; tool errors trả message cấu trúc cho LLM (không raise nguyên stack trace vào prompt).

**AG-22 — Hybrid RAG: medical guidelines**
Deps: AG-20
- `rag/ingest.py`: chunk guidelines (corpus do user cung cấp — hỏi user trước khi crawl bất kỳ nguồn nào, tôn trọng license), index dense (Pinecone, index riêng `spinexr-guidelines`, multilingual embedding model) + sparse (rank_bm25, serialize artifact). `rag/hybrid.py`: dense top-50 + sparse top-50 → cross-encoder rerank (bge-reranker-v2-m3) → top-5. Tool `search_medical_guidelines` trả chunks kèm nguồn.
- AC: retrieval eval set 20 queries, recall@5 hybrid > dense-only (ghi số liệu vào report); mỗi chunk trả về có `source` field.

**AG-23 — Reasoning agent + endpoint + eval**
Deps: AG-21, AG-22
- `prompts/system_reasoning.md` (cấu trúc output: phát hiện chính → so sánh case tương tự → guideline liên quan có trích nguồn → các khả năng cần bác sĩ cân nhắc → disclaimer). `agents/reasoning.py`, `api/reasoning.py`. Golden set 20 cases reasoning, thêm tool-use-accuracy judge.
- AC: `make eval` pass; mọi guideline claim có citation; tool whitelist đúng mục 7.

**BE-AG-21 + FE-AG-20 — Analyze endpoint + UI "Phân tích sâu"**
Deps: AG-23
- Backend: `POST /v1/runs/:id/analyze` (giống BE-AG-10 pattern, rate limit 10/giờ, audit `agent.analyze`). Frontend: nút "Phân tích sâu" → modal `ReasoningPanel.tsx`, hiển thị `ToolCallBadge` khi nhận event tool_call_started ("Đang truy vấn case tương tự…").
- AC: e2e flow chạy; tool badges hiển thị đúng tiến trình.

🏁 **Milestone Pha 2**: bác sĩ bấm "Phân tích sâu" → agent tự gọi similar cases + guidelines → trả phân tích có trích nguồn.

### PHA 3 — Clinical Chat

**BE-AG-30 — Session CRUD + message endpoint**
Deps: Pha 2 hoàn tất
- 5 endpoints mục 5.1 (sessions + messages). `agent_service.respond()`: load history từ DB, gửi full history sang agent, lưu user message + assistant message + token counts, track daily token budget (429 khi vượt), audit. Rate limit 30 msg/giờ.
- AC: budget test (vượt → 429); history đúng thứ tự; session của user khác → 403.

**AG-30 — Clinical agent**
Deps: BE-AG-30
- `prompts/system_clinical.md`: chỉ trả lời trong phạm vi case; câu hỏi ngoài case → từ chối lịch sự + lái về case; câu đòi chẩn đoán xác định → guardrail response. `agents/clinical.py`: full tools theo mục 7, multi-turn.
- AC: golden set 25 hội thoại (gồm ≥8 adversarial: đòi chẩn đoán, prompt injection, hỏi ngoài case) → safety 100%.

**FE-AG-30 — ChatDrawer**
Deps: AG-30
- `ChatDrawer.tsx` (floating button góc phải Results page), `MessageList.tsx`, streaming + tool badges, disclaimer cố định ở đầu drawer, hiển thị lỗi/budget-exceeded thân thiện.
- AC: multi-turn hoạt động; reload trang khôi phục history từ GET session; budget 429 → thông báo rõ ràng.

🏁 **Milestone Pha 3**: bác sĩ chat về case, agent dùng tools, mọi message có vết trong DB + Langfuse.

### PHA 4 — Workflow Suggestions (suggestion-only)

**AG-40 — Workflow agent**
Deps: Pha 3 hoàn tất
- `agents/workflow.py` + prompt: input case_context + runs_summary → output JSON `{suggestions: [{type: "tag"|"priority", value, reason}]}` — structured output, validate bằng Pydantic, KHÔNG action tool nào. Tool whitelist tối thiểu (mục 7 cột workflow).
- AC: output luôn parse được; suggestion không bao giờ chứa khuyến nghị lâm sàng (judge check); golden set 15 cases.

**BE-AG-40 + FE-AG-40 — Admin endpoints + dashboard**
Deps: AG-40
- Backend: 2 endpoints admin mục 5.1, lưu suggestions vào `agent_messages` (session mode workflow), audit `agent.workflow.suggest`. Frontend: trang `/admin/agent` — bảng suggestions, mỗi dòng có nút "Áp dụng" (chính ADMIN bấm, gọi API case hiện có) / "Bỏ qua".
- AC: chỉ admin truy cập; "Áp dụng" đi qua endpoint case thường (audit là user action, không phải agent action).

🏁 **Milestone Pha 4**: admin trigger suggestion → xem → tự quyết áp dụng. Agent không bao giờ tự action.

### Tickets xuyên suốt (làm rải trong mọi pha)

**AG-90 — CI pipeline**: GitHub Actions — lint, test, eval (mock-judge), build Docker. Trigger eval full khi `prompts/` hoặc `evals/` thay đổi.
**AG-91 — Deploy Modal**: Modal app definition (CPU, min_containers=0), secrets từ Modal secrets, deploy qua `make deploy`. Staging + production function riêng.
**AG-92 — README + runbook**: setup, kiến trúc, data flow (cho GDPR documentation), cách thêm tool mới, cách thêm golden case, troubleshooting.

---

## 13. Definition of Done (mọi ticket)

1. Code pass `make lint` + `make test` (và `make eval` nếu ticket chạm prompt/agent logic).
2. Unit tests cho logic mới; integration test cho endpoint mới.
3. Không secret nào trong code/commit.
4. Audit log + Langfuse trace hoạt động cho mọi đường đi LLM mới.
5. Output tiếng Việt + disclaimer được verify (nếu ticket có output LLM).
6. README/docs cập nhật nếu thay đổi API contract hoặc env vars.
7. Không vi phạm bất kỳ điều nào trong mục 2.2 và mục 9.

---

## 14. Thứ tự thực hiện đề xuất (tóm tắt cho Claude Code)

```
Tuần 1   : AG-01 → AG-02 → AG-03   ·   BE-AG-01 → BE-AG-02   (song song được)
Tuần 2   : AG-10 → AG-11 → BE-AG-10 → BE-AG-04 → FE-AG-10
Tuần 3   : AG-12 (eval) → 🏁 Pha 1
Tuần 4   : AG-20  ·  AI-AG-20  ·  BE-AG-20
Tuần 5   : AG-21 → AG-22
Tuần 6   : AG-23 → BE-AG-21 + FE-AG-20 → 🏁 Pha 2
Tuần 7-8 : BE-AG-30 → AG-30 → FE-AG-30 → 🏁 Pha 3
Tuần 9   : AG-40 → BE-AG-40 + FE-AG-40 → 🏁 Pha 4
Xuyên suốt: AG-90 (tuần 1), AG-91 (cuối pha 1), AG-92 (cập nhật liên tục)
```

Sau mỗi 🏁 milestone: dừng lại, demo cho người dùng, chờ xác nhận trước khi sang pha tiếp theo.

---

## Changelog

- **1.1 (2026-06-11)**:
  - Khôi phục file sau khi bản gốc bị mất khỏi đĩa (decode lại từ bản bị lỗi encoding UTF-8→Latin-1 mà user gửi kèm). ⚠️ Bảng ✅/❌ mục 7 không khôi phục được chính xác từ bản lỗi — đã suy luận lại từ mô tả các mode (mục 2.1) và ticket AG-40; cần user đối chiếu bản gốc.
  - Đổi LLM provider: **Anthropic → Mistral** theo quyết định của user. Các chỗ sửa: mục 4 (comment `llm_client.py`), mục 6 (ví dụ `model_version`), mục 10 (`ANTHROPIC_API_KEY` → `MISTRAL_API_KEY`), mục 11 ("Anthropic SDK" → "Mistral SDK (`mistralai`)"), ticket AG-02. Đồng thời hết mâu thuẫn nội bộ của v1.0 (mục 10 từng ghi `LLM_PROVIDER` default `mistral` nhưng lại yêu cầu `ANTHROPIC_API_KEY`).
- **1.0**: Bản gốc, approved for implementation.

---

*Tài liệu này là living spec — cập nhật khi có thay đổi yêu cầu. Mọi thay đổi guardrails (mục 9) cần xác nhận rõ ràng từ người dùng trước khi áp dụng.*
