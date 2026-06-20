# SpineXR — Spec Giai đoạn 2 (Full)
**Version**: 1.0 · **Trạng thái**: Draft for implementation (sau khi GĐ1 hoàn tất + đánh giá)
**Giai đoạn**: 2 — Sản phẩm đầy đủ, phục vụ **bệnh nhân EU**
**Quan hệ tài liệu**: tiếp nối `spec-phase-1.md`; bổ sung cho `spec.md` (product spec gốc) và `spec-agent.md`.
**Repos**: `SpineXR-frontend` · `SpineXR-backend` · `SpineXR-ai` · `SpineXR-agent`

---

## 0. Hướng dẫn cho Claude Code (ĐỌC TRƯỚC TIÊN)

Phục vụ **bốn** Claude Code (mỗi repo một phần). Cách dùng giống `spec-phase-1.md` mục 0:
1. Đọc **mục 1–5** (context + scope + nâng cấp + dữ liệu/GDPR + LLM) — bắt buộc mọi repo.
2. Đọc **mục repo bạn phụ trách** (6.x) + ticket (7.x), trong đó có phần **"Nâng cấp từ GĐ1"**.
3. **⚠️ LƯU Ý PHÁP LÝ** = ràng buộc bắt buộc. Giai đoạn 2 luật **đổi từ PDPL (VN) sang GDPR (EU) + MDR** — đọc kỹ mục 4 và 8.
4. **✓** đã chốt · **⚠️ MỞ** chưa chốt, không tự quyết.
5. Branch: `p2/<repo>-<id>-mo-ta`; mỗi PR pass lint + test + AC.
6. **Đây là hệ thống y tế dùng trên bệnh nhân thật ở EU.** Output AI luôn tham khảo; bác sĩ quyết định cuối. Xem guardrails mục 6.3 + 8.

> **⚠️ ĐIỀU KIỆN TIÊN QUYẾT**: KHÔNG bắt đầu Giai đoạn 2 trên bệnh nhân thật trước khi giải quyết **MDR + DPIA + lawful basis** (mục 8). Đây có thể là chặn pháp lý lớn nhất của dự án ở EU. Có thể **code và test** trên dữ liệu giả/đã ẩn danh trong lúc chờ, nhưng không go-live lâm sàng cho tới khi compliance xong.

---

## 1. Bối cảnh & mục tiêu Giai đoạn 2

### 1.1 Khác biệt cốt lõi so với GĐ1
| | Giai đoạn 1 (Trial) | Giai đoạn 2 (Full) |
|---|---|---|
| Người dùng | Bác sĩ VN (dùng thử) | Bác sĩ EU (sản phẩm thật) |
| Bệnh nhân | — (không lưu) | **Bệnh nhân EU** |
| Lưu trữ | Không lưu gì | **Lưu đầy đủ** (case, ảnh, kết quả, lịch sử) |
| Luật chính | PDPL (VN) | **GDPR + MDR (EU)** |
| De-id client | BẮT BUỘC (flag ON) | **Bỏ** (flag OFF) — xem mục 4.2 |
| Chức năng | Lesion + chat cơ bản + báo cáo | **Đầy đủ** (xem 1.2) |
| Agent | Gọn (3 node) | **Multi-agent đầy đủ** (5 node) + nút "Phân tích sâu" |

### 1.2 Chức năng đầy đủ Giai đoạn 2 (✓)
- Quản lý case đầy đủ: tạo case, upload nhiều ảnh, lưu lịch sử, soft-delete (theo `spec.md`).
- **Bác sĩ chỉnh sửa bounding-box** (thêm/sửa/xóa) sau khi AI trả kết quả → lưu `annotations`.
- **Chat lâm sàng multi-turn** (có lưu session) về case.
- **Phân tích sâu** (nút trong chat): multi-agent fan-out — similar cases + guidelines + reasoning tổng hợp.
- **Viết báo cáo** đầy đủ, có trích nguồn.
- Tìm ca tương tự (Pinecone), tra guideline (hybrid RAG), map ontology, thống kê đồng xuất hiện.

---

## 2. Phạm vi & Nâng cấp từ GĐ1

### 2.1 TRONG phạm vi GĐ2 (✓)
- Toàn bộ pipeline persistent (case/upload/inference_runs) — kích hoạt mô hình của `spec.md`.
- `annotations` (chỉnh sửa bác sĩ) + agent session/message/tool_call persistence.
- Multi-agent đầy đủ: orchestrator + retrieval specialist + radiology interpreter + verifier + synthesizer.
- Tools: `get_run_result`, `get_case_history`, `get_annotations`, `find_similar_cases`, `search_guidelines`, `lookup_medical_ontology`, `compute_cooccurrence`, `verify_claim_grounding`.
- Pinecone (qua `spinexr-ai`) + hybrid RAG guidelines.
- Light path (chat thường) vs heavy path (phân tích sâu).

### 2.2 NGOÀI phạm vi / sub-phase sau (⚠️)
- ⚠️ `inspect_image_region` (vision LLM nhìn ảnh): **để sub-phase riêng trong GĐ2**, làm sau cùng, với cảnh báo mạnh (mục 6.3.1). KHÔNG làm đầu GĐ2.
- ⚠️ MỞ: retraining loop từ doctor corrections (xem `spec.md` mục feedback) — pipeline riêng ở `spinexr-ai`, team chốt thời điểm.

### 2.3 Nâng cấp từ GĐ1 (tổng quan — chi tiết ở mục 6)
1. **Frontend**: tắt flag de-id (`NEXT_PUBLIC_DEIDENTIFY=off`, **giữ code**); bật upload DICOM; thêm UI quản lý case + chỉnh bbox + nút "Phân tích sâu" + hiển thị similar cases.
2. **Backend**: chuyển từ luồng ephemeral `/v1/trial/*` sang **luồng persistent** dùng `cases/uploads/inference_runs`; thêm bảng `annotations` + agent session tables; thêm internal API cho agent; PII detector chuyển vai trò (mục 4.2).
3. **Agent**: mở rộng graph 3 node → 5 node + tools; thêm session persistence; routing light/heavy.
4. **AI**: thêm `/retrieve/similar` (Pinecone) + upsert embedding.
> Form đánh giá ẩn danh của GĐ1 có thể giữ lại như kênh feedback sản phẩm (không bắt buộc).

### 2.4 Non-goals vĩnh viễn (mọi giai đoạn)
- Agent KHÔNG chẩn đoán cuối, không khuyến nghị điều trị/thuốc, không tự thay đổi trạng thái lâm sàng. Chỉ hỗ trợ.

---

## 3. Kiến trúc Giai đoạn 2

### 3.1 Deploy (✓ toàn bộ EU — như GĐ1)
| Thành phần | Hạ tầng | Ghi chú |
|---|---|---|
| Frontend | Vercel | |
| Backend | Fly.io (Paris `cdg`) | |
| Postgres | Neon (Frankfurt) | ⚠️ tier compliance — mục 4.4 |
| AI (YOLO + embedding + Pinecone query) | Modal (GPU) | + endpoint `/retrieve/similar` |
| Agent (multi-agent) | Fly.io (Paris `cdg`) | mở rộng từ GĐ1 |
| LLM | Gemini API (**paid bắt buộc**) | mục 5 |
| Vector store | Pinecone | index ảnh (similar) + index guidelines (RAG), tách riêng |

> **⚠️ LƯU Ý PHÁP LÝ (residency + DPA)**: Toàn bộ ở EU phục vụ bệnh nhân EU. Mọi bên xử lý dữ liệu (Gemini, Modal, Fly.io, Neon, Pinecone) phải có **DPA (Data Processing Agreement)** và lý tưởng là endpoint/region EU. Team rà soát DPA của từng provider trước go-live.

### 3.2 Topology multi-agent (✓)
```
[Bác sĩ — chat về case]
        ▼
[Orchestrator]  ── giữ session state, lập kế hoạch, định tuyến light/heavy, tổng hợp
   │   light path (câu hỏi đơn giản):
   │      orchestrator → synthesizer → verifier → END
   │   heavy path (nút "Phân tích sâu"):
   ├──► [Retrieval specialist] ── find_similar_cases (Pinecone) + search_guidelines (hybrid RAG)
   ├──► [Radiology interpreter] ── get_run_result + get_annotations + compute_cooccurrence + lookup_medical_ontology
   │         (⚠️ + inspect_image_region ở sub-phase sau)
   ▼
[Verifier] ── verify_claim_grounding: soi mọi claim có bằng chứng, chặn vượt ranh giới, kiểm citation
   │   chưa đạt → quay lại synthesizer (reflection, giới hạn vòng)
   ▼
[Synthesizer] → câu trả lời + citation + disclaimer → stream về bác sĩ
```
> **Lý do giữ multi-agent**: verifier tách phần *sinh nội dung* khỏi *kiểm chứng* — chốt an toàn cốt lõi cho y tế. Đây là biện minh chính cho độ phức tạp multi-agent.

### 3.3 Luồng dữ liệu GĐ2 (persistent)
```
[Browser bác sĩ — EU]  upload ảnh (DICOM/JPEG/PNG, KHÔNG cần de-id — mục 4.2)
        ▼  presigned URL
[S3 EU] ←─ ảnh lưu (private, presigned TTL ngắn)
        ▼
[Backend EU]  tạo Case + Upload + InferenceRun (persistent) → dispatch AI
        ▼
[AI — Modal]  YOLO → JSON; + upsert embedding lên Pinecone (cho similar sau này)
        ▼
[Backend]  lưu result_json vào InferenceRun; tạo annotations source='ai_prediction'
        ▼
[Browser]  render overlay; bác sĩ chỉnh bbox (thêm/sửa/xóa) → lưu annotations
        ▼  chat / phân tích sâu / báo cáo:
[Backend → Agent]  agent gọi NGƯỢC internal API lấy data theo case-scope
        ▼  redact PII trước khi vào LLM (mục 4.3)
[Gemini paid]  → stream về; lưu agent_session/message/tool_call
```

---

## 4. ⚠️ Dữ liệu, lưu trữ & quyền riêng tư (GDPR)

Giai đoạn 2 **lưu dữ liệu bệnh nhân thật** → luật đổi hoàn toàn so với GĐ1.

### 4.1 ⚠️ LƯU Ý PHÁP LÝ — GDPR cốt lõi
- **Dữ liệu sức khỏe là "special category"** (GDPR Điều 9) — mức bảo vệ cao nhất. Cần **lawful basis** rõ ràng (thường là *explicit consent* của bệnh nhân, hoặc cơ sở chăm sóc sức khỏe theo Art 9(2)(h)). ⚠️ MỞ — team + luật sư chốt lawful basis.
- **Quyền của chủ thể dữ liệu** (phải hỗ trợ được về kỹ thuật): truy cập, chỉnh sửa, **xóa (erasure)**, hạn chế xử lý. → Vì giờ lưu dữ liệu, schema + service phải hỗ trợ xóa/ẩn danh theo yêu cầu (soft-delete đã có, nhưng erasure thật cần xóa cứng + xóa khỏi Pinecone + backup).
- **DPIA (Data Protection Impact Assessment)**: gần như chắc chắn cần cho AI xử lý dữ liệu sức khỏe quy mô. ⚠️ MỞ — team thực hiện trước go-live.
- **Retention policy**: định thời gian lưu + tự xóa. ⚠️ MỞ.

### 4.2 De-identification ở GĐ2 — chuyển vai trò (KHÔNG còn bắt buộc, nhưng đừng xóa)
> **⚠️ LƯU Ý PHÁP LÝ**: Ở GĐ1, de-id client là bắt buộc để tránh cross-border PII VN→EU. Ở GĐ2 (bệnh nhân EU, server EU, GDPR điều chỉnh), **không còn yêu cầu cross-border đó** → **bỏ flag de-id client** (`NEXT_PUBLIC_DEIDENTIFY=off`). NHƯNG:
- **Giữ lại code de-id** (chỉ tắt flag) — phòng khi có bệnh nhân VN trở lại, hoặc tái dùng cho data minimization.
- **Data minimization (GDPR Art 5)** vẫn khuyến khích: chỉ gửi sang bên thứ ba (LLM, vision) dữ liệu tối thiểu cần. → **PII redaction trước khi vào LLM vẫn áp dụng** (mục 4.3). Với `inspect_image_region` (ảnh vào vision LLM), cân nhắc vẫn de-id ảnh để giảm phơi nhiễm — dù hợp pháp.
- **PII detector của GĐ1**: ở GĐ2 không còn là "cổng cross-border". Có thể chuyển thành **kiểm tra chất lượng/cảnh báo** hoặc tắt. ⚠️ MỞ — team chốt.

### 4.3 ⚠️ Ranh giới gửi sang bên thứ ba (vẫn quan trọng ở GĐ2)
| Luồng | Gửi gì | Yêu cầu GĐ2 |
|---|---|---|
| Ảnh → YOLO (Modal) | Ảnh bệnh nhân | DPA với Modal; region EU; lưu S3 EU |
| JSON kết quả → LLM | Nhãn + tọa độ | Không định danh — an toàn |
| Chat input / case notes → LLM | Có thể chứa PII | **Redact trước khi gửi** (data minimization) — `core/redaction.py` |
| Ảnh crop → vision LLM (inspect_image_region) | Pixel ảnh | ⚠️ Cân nhắc de-id ảnh; DPA; xem 6.3.1 |

> **⚠️ Nhắc lại**: `cases.notes` và free-text do bác sĩ nhập có thể chứa PII bệnh nhân → redact trước khi đưa vào prompt LLM. Không gửi `patient_code` thô — thay placeholder.

### 4.4 ⚠️ LƯU Ý PHÁP LÝ — tier hạ tầng compliance
- **Neon**: chứng nhận HIPAA/SOC2 chỉ có ở **tier Scale** (đắt hơn Launch ~2x). Dữ liệu sức khỏe thật → cân nhắc tier Scale hoặc managed Postgres có chứng nhận phù hợp. ⚠️ MỞ — team chốt theo yêu cầu compliance.
- **Modal**: regional multiplier EU + non-preemptible — chi phí production cao hơn dev.
- Mọi provider cần DPA (mục 3.1).

---

## 5. ⚠️ Chính sách LLM Giai đoạn 2

### 5.1 ✓ Gemini Flash — **PAID tier BẮT BUỘC**
> **⚠️ LƯU Ý PHÁP LÝ**: GĐ2 phục vụ **người dùng EU** → theo điều khoản Gemini, client phục vụ người dùng EU **phải dùng paid tier** (free tier không được phép). Đồng thời paid tier **không train trên data của bạn** + có hợp đồng dữ liệu — bắt buộc cho dữ liệu bệnh nhân. KHÔNG dùng free tier ở GĐ2 production.
- Provider abstraction (`core/llm_client.py`) giữ nguyên.
- ⚠️ MỞ: model cụ thể + route phần suy luận lâm sàng/verifier sang model mạnh hơn — benchmark trên test set tiếng Việt/Anh y khoa rồi chốt. (Lưu ý: GĐ2 EU có thể cần output ngôn ngữ khác tiếng Việt — ⚠️ MỞ về đa ngôn ngữ.)
- DPA với Google + cân nhắc endpoint EU (Vertex AI region EU).

---

## 6. Yêu cầu theo từng sub-project

### 6.1 SpineXR-ai (YOLO + embedding + Pinecone)
**Nâng cấp từ GĐ1**: GĐ1 chỉ dùng `/predict`. GĐ2 thêm retrieval.
- **`/predict`**: giữ; bổ sung **upsert embedding** lên Pinecone (index ảnh) sau khi inference, để phục vụ `find_similar_cases`. Embedding dùng backbone YOLO hoặc model embedding chuyên — ⚠️ MỞ (đảm bảo nhất quán giữa upsert và query).
- **`/retrieve/similar`** (MỚI): nhận `upload_id`/`s3_key` + `top_k` → query Pinecone → trả `matches[{case_id, upload_id, score, labels}]`. Auth `AI_SERVICE_TOKEN`. (Xem `spec-agent.md` mục 5.4.)
- ⚠️ MỞ: retraining pipeline từ `annotations` (doctor corrections) — module `feedback/` riêng, làm sau.

### 6.2 SpineXR-backend — luồng persistent đầy đủ
**Nâng cấp từ GĐ1**: bỏ luồng ephemeral `/v1/trial/*`; dùng mô hình persistent của `spec.md`.

Schema (migration GĐ2):
- **Dùng lại** (đã có theo `spec.md`): `cases`, `uploads`, `inference_runs`, `users`, `refresh_tokens`, `audit_logs`.
- **MỚI — `annotations`** (chỉnh sửa bác sĩ):
```sql
CREATE TABLE annotations (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  upload_id       UUID NOT NULL REFERENCES uploads(id),
  inference_run_id UUID REFERENCES inference_runs(id),
  source          TEXT NOT NULL,   -- 'ai_prediction'|'doctor_kept'|'doctor_modified'|'doctor_added'|'doctor_deleted'
  parent_annotation_id UUID REFERENCES annotations(id),
  label           TEXT NOT NULL,
  bbox_x1 REAL, bbox_y1 REAL, bbox_x2 REAL, bbox_y2 REAL,
  vertebra        TEXT,
  confidence      REAL,            -- chỉ với source='ai_prediction'
  created_by      UUID NOT NULL REFERENCES users(id),
  created_at      TIMESTAMPTZ DEFAULT now(),
  deleted_at      TIMESTAMPTZ
);
CREATE INDEX idx_annotations_upload ON annotations(upload_id) WHERE deleted_at IS NULL;
```
- **MỚI — agent tables** (xem `spec-agent.md` mục 6): `agent_sessions`, `agent_messages`, `agent_tool_calls`. `agent_sessions` dùng `SoftDeleteMixin`, có `model_version` để truy vết.

Endpoints (theo `spec.md` mục 5 + agent):
- Full case/upload/inference flow (persistent) — thay luồng trial.
- **Annotations**: `GET /v1/runs/:id/annotations`, `POST /v1/runs/:id/annotations`, `PATCH /v1/annotations/:id`, `DELETE /v1/annotations/:id`, `POST /v1/runs/:id/finalize`.
- **Agent (chat persistent)**: `POST /v1/agent/sessions`, `GET /v1/agent/sessions`, `GET /v1/agent/sessions/:id`, `POST /v1/agent/sessions/:id/messages` (SSE), `DELETE /v1/agent/sessions/:id`. Body message hỗ trợ cờ `deep_analysis: bool` (light vs heavy path).
- **Internal cho agent** (`api/v1/internal.py`): `GET /internal/agent/runs/:id`, `GET /internal/agent/cases/:id` (notes đã redact), `GET /internal/agent/runs/:id/annotations`, `POST /internal/agent/audit`. Case-scope verification (agent chỉ đọc data thuộc case được ủy quyền).
- **Báo cáo**: `POST /v1/runs/:id/report` (qua agent).
- **GDPR**: endpoint hỗ trợ data subject rights (xóa/ẩn danh case + xóa khỏi Pinecone) — ⚠️ MỞ chi tiết.

Khác:
- **Redaction** (`core/redaction.py`): áp cho mọi `case_context`/chat input trước khi gửi agent/LLM.
- **Audit**: thêm `agent.session.start/close`, `agent.message`, `agent.tool_call`, `agent.guardrail_triggered`, `annotation.*`. Audit y tế phải truy được agent đã thấy gì/nói gì.
- **Rate limit + token budget** per user (theo `spec-agent.md` mục 9.5).
- **De-id detector GĐ1**: chuyển vai trò hoặc tắt (mục 4.2) — ⚠️ MỞ.

> **⚠️ LƯU Ý PHÁP LÝ (audit)**: Vì là dữ liệu y tế thật, mọi tool call + LLM output phải có vết (agent_tool_calls + Langfuse) để truy nguồn khi có tranh chấp lâm sàng.

### 6.3 SpineXR-agent — multi-agent đầy đủ
**Nâng cấp từ GĐ1**: graph 3 node → 5 node + tools + session.

Cấu trúc mở rộng (thêm vào GĐ1):
```
app/
├── graph/
│   ├── state.py                # + retrieved_evidence, verdict, scratchpad, case_id, scope
│   ├── orchestrator.py         # + routing light/heavy, get_case_history
│   ├── retrieval_specialist.py # MỚI
│   ├── radiology_interpreter.py# MỚI
│   ├── verifier.py             # mở rộng: verify_claim_grounding
│   └── synthesizer.py          # + citation
├── tools/
│   ├── registry.py             # @tool → JSON schema; whitelist per node; enforce limits
│   ├── inference_tools.py      # get_run_result, get_case_history, get_annotations
│   ├── retrieval_tools.py      # find_similar_cases (gọi spinexr-ai)
│   ├── kb_tools.py             # search_medical_guidelines (hybrid RAG)
│   ├── ontology_tools.py       # lookup_medical_ontology
│   └── stats_tools.py          # compute_cooccurrence (deterministic, KHÔNG LLM)
├── rag/                        # ingest + hybrid (dense Pinecone + sparse BM25 + rerank)
└── core/
    ├── backend_client.py       # gọi ngược backend internal API
    └── ai_client.py            # gọi spinexr-ai /retrieve/similar
```

Tool authorization matrix (enforce trong `registry.py`):
| Tool | orchestrator | retrieval | radiology | verifier |
|---|---|---|---|---|
| `get_case_history` | ✓ | | | |
| `get_run_result` | | | ✓ | |
| `get_annotations` | | | ✓ | |
| `find_similar_cases` | | ✓ | | |
| `search_medical_guidelines` | | ✓ | | |
| `lookup_medical_ontology` | | | ✓ | |
| `compute_cooccurrence` | | | ✓ | |
| `verify_claim_grounding` | | | | ✓ |

Quy tắc cứng: tool ngoài whitelist → chặn + log `agent.guardrail_triggered`; mọi tool nhận `case_id` scope, chỉ đọc data thuộc case đó; timeout 10s/tool; max 8 tool calls + 15 LLM iterations/lượt; agent KHÔNG ghi data lâm sàng.

LangGraph: Postgres checkpointer (khớp `agent_sessions`); conditional edge tại orchestrator (light/heavy) + tại verifier (reflection); streaming node → SSE; Langfuse tracing cây multi-agent.

Công nghệ tool (tham chiếu `spec-agent.md` mục 2 chi tiết):
- `search_medical_guidelines`: hybrid RAG — dense (embedding + Pinecone index guidelines) + sparse (BM25) → rerank (⚠️ MỞ: BGE-reranker-v2-m3 vs Qwen3-Reranker — benchmark tiếng Việt). Citation theo span.
- `compute_cooccurrence`: ma trận đồng xuất hiện tính offline từ training data; tool chỉ lookup. **Không LLM.**
- `lookup_medical_ontology`: ⚠️ MỞ — bảng curated (do bác sĩ duyệt) cho 7 nhãn vs UMLS/BioPortal API. Mặc định: bảng curated.

> **⚠️ LƯU Ý PHÁP LÝ (guardrails)**: Output kết thúc bằng disclaimer; agent KHÔNG chẩn đoán cuối/khuyến nghị điều trị; surface bất đồng giữa các node thay vì giấu; ưu tiên ý kiến bác sĩ (qua `get_annotations` — nếu bác sĩ đã xóa bbox, agent không bảo vệ nó); câu hỏi ngoài case → từ chối lịch sự.

#### 6.3.1 ⚠️ `inspect_image_region` (vision LLM) — sub-phase sau, cảnh báo mạnh
> **⚠️ LƯU Ý**: Làm **sau cùng** trong GĐ2. Vision LLM **ảo giác nặng trên ảnh y khoa**, không có model chuyên cột sống. Khi làm:
> - Output là **đáng tin thấp nhất** hệ thống; **luôn** qua verifier; **không bao giờ** ghi đè YOLO; gắn nhãn "ấn tượng thị giác AI, chưa kiểm chứng".
> - Cân nhắc de-id ảnh crop trước khi gửi (data minimization), dù GDPR cho phép.
> - ⚠️ MỞ: model vision cụ thể — benchmark khi làm.

### 6.4 SpineXR-frontend — UI đầy đủ
**Nâng cấp từ GĐ1**:
- **Tắt flag de-id** (`NEXT_PUBLIC_DEIDENTIFY=off`) — **giữ code module**. Bật upload DICOM (ngoài JPEG/PNG).
- **Quản lý case**: danh sách case, tạo case, upload nhiều ảnh, lịch sử (theo `spec.md` mục 7).
- **Chỉnh sửa bbox**: canvas vẽ/sửa/xóa bbox; gọi annotations API; nút "Hoàn tất review" → `finalize`. ⚠️ MỞ: chi tiết UX canvas (undo/redo, phím tắt).
- **Chat lâm sàng** (`ChatDrawer`): session persistent (load lịch sử từ `GET session`); nút **"Phân tích sâu"** (gửi `deep_analysis: true`); hiển thị `ToolCallBadge` ("đang truy vấn ca tương tự…", "đang kiểm chứng…"); disclaimer cố định.
- **Hiển thị similar cases + citation** trong kết quả phân tích sâu.
- **Báo cáo** đầy đủ + export.
- **GDPR UI**: consent flow + cơ chế cho quyền chủ thể dữ liệu — ⚠️ MỞ.

---

## 7. Tickets theo repo

Quy ước: `AI-P2-*`, `BE-P2-*`, `AG-P2-*`, `FE-P2-*`. Làm theo dependency; nhiều ticket nâng cấp trực tiếp từ GĐ1.

### 7.1 SpineXR-ai
- **AI-P2-01 — Upsert embedding lên Pinecone** (sau /predict). Deps: —. AC: embedding upsert đúng index; nhất quán model.
- **AI-P2-02 — Endpoint `/retrieve/similar`**. Deps: AI-P2-01. AC: trả matches đúng schema; latency p95 < 3s; auth token.
- **AI-P2-03 (⚠️ sub-phase) — Retraining pipeline từ annotations**. Deps: BE-P2 annotations export. AC: export → train offline → eval không regress.

### 7.2 SpineXR-backend
- **BE-P2-01 — Migration `annotations` + agent tables**. Deps: —. AC: migrate/rollback sạch; soft-delete; model tests.
- **BE-P2-02 — Chuyển sang luồng persistent** (bỏ ephemeral `/v1/trial/*`; dùng case/upload/inference). Deps: BE-P2-01. AC: full flow upload→YOLO→lưu result; annotations 'ai_prediction' tạo tự động.
- **BE-P2-03 — Annotations API + finalize**. Deps: BE-P2-02. AC: thêm/sửa/xóa giữ prediction gốc; `parent_annotation_id` đúng; finalize cập nhật trạng thái.
- **BE-P2-04 — Agent session CRUD + message endpoint (light/heavy)**. Deps: BE-P2-01, AG-P2-*. AC: history đúng thứ tự; token budget 429; session user khác → 403.
- **BE-P2-05 — Internal API cho agent + case-scope verification**. Deps: BE-P2-02. AC: agent đọc case ngoài scope → 403; notes redact.
- **BE-P2-06 — Redaction áp toàn cục + audit mở rộng**. Deps: BE-P2-04. AC: case notes/chat input redact trước khi gửi; audit ghi đủ, không PII thừa.
- **BE-P2-07 (⚠️ GDPR) — Erasure/retention + data subject rights**. Deps: BE-P2-02. AC: xóa case → xóa DB + Pinecone + S3; có retention job. ⚠️ chi tiết theo team/luật sư.

### 7.3 SpineXR-agent
- **AG-P2-01 — Tool registry + agent loop (LangGraph mở rộng)**. Deps: GĐ1 agent. AC: whitelist enforce; vượt limit dừng; loop test mock.
- **AG-P2-02 — Tools inference + retrieval + ontology + stats**. Deps: AG-P2-01, AI-P2-02, BE-P2-05. AC: mock clients; tool error trả cấu trúc (không leak stack vào prompt); `compute_cooccurrence` không gọi LLM.
- **AG-P2-03 — Hybrid RAG guidelines**. Deps: AG-P2-01. Ingest + dense+sparse+rerank; citation span. AC: retrieval eval, recall@5 hybrid > dense-only (ghi số liệu); chunk có `source`. ⚠️ nguồn corpus + reranker chốt với team trước.
- **AG-P2-04 — Multi-agent đầy đủ (5 node) + light/heavy + session checkpointer**. Deps: AG-P2-02, AG-P2-03. AC: light path nhanh; heavy fan-out đúng; verifier reflection; mọi guideline claim có citation; safety 100% (golden set có adversarial).
- **AG-P2-05 (⚠️ sub-phase) — inspect_image_region (vision)**. Deps: AG-P2-04. AC: output luôn qua verifier + gắn nhãn chưa kiểm chứng; không ghi đè YOLO. **Làm sau cùng.**
- **AG-P2-06 — Eval mở rộng + Langfuse multi-agent trace**. Deps: AG-P2-04. AC: `make eval` pass; trace cây hiển thị đúng.

### 7.4 SpineXR-frontend
- **FE-P2-01 — Tắt flag de-id (giữ code) + bật DICOM**. Deps: —. AC: flag off bỏ qua de-id; upload DICOM hoạt động; code de-id vẫn còn.
- **FE-P2-02 — Quản lý case đầy đủ**. Deps: BE-P2-02. AC: list/create/upload/history.
- **FE-P2-03 — Canvas chỉnh bbox + finalize**. Deps: BE-P2-03. AC: vẽ/sửa/xóa; gọi API đúng; finalize. ⚠️ UX chi tiết chốt sau.
- **FE-P2-04 — ChatDrawer persistent + nút Phân tích sâu + tool badges**. Deps: BE-P2-04, AG-P2-04. AC: load lịch sử; deep_analysis flag; badges đúng tiến trình; budget 429 thân thiện.
- **FE-P2-05 — Hiển thị similar cases + citation + báo cáo + export**. Deps: AG-P2-04. AC: render nguồn; báo cáo + export.
- **FE-P2-06 (⚠️ GDPR) — Consent flow + data subject rights UI**. Deps: BE-P2-07. ⚠️ chi tiết theo team/luật sư.

### 7.5 Xuyên suốt
- **P2-CI** — như GĐ1, thêm eval full khi prompt/RAG đổi.
- **P2-DEPLOY** — EU; cân nhắc Neon Scale (compliance); DPA mọi provider; endpoint LLM EU.
- **P2-DOCS** — README + cập nhật "Data Flow & Privacy" cho GDPR; tài liệu DPIA.

---

## 8. ⚠️ Tổng hợp lưu ý pháp lý/chính sách GĐ2 (đọc kỹ trước go-live)

1. **⚠️ MDR (Medical Device Regulation) — chặn lớn nhất**: một công cụ hỗ trợ quyết định lâm sàng ảnh hưởng tới chẩn đoán **có thể là thiết bị y tế được quản lý ở EU** (khả năng Class IIa trở lên), cần **CE marking** để dùng lâm sàng. Agent (LLM sinh phân tích/báo cáo) làm tăng rủi ro phân loại này. **BẮT BUỘC team + chuyên gia regulatory đánh giá trước khi dùng trên bệnh nhân thật.** Có thể code/test trên data giả trong lúc chờ.
2. **GDPR**: dữ liệu sức khỏe = special category (Art 9) → cần lawful basis (thường explicit consent); hỗ trợ quyền chủ thể (truy cập/xóa/sửa); **DPIA** trước go-live; retention policy.
3. **DPA mọi bên xử lý** (Gemini, Modal, Fly, Neon, Pinecone) + region/endpoint EU khi có.
4. **LLM paid tier bắt buộc** (người dùng EU + không train trên data); redact chat input/notes (data minimization).
5. **De-id**: bỏ flag client (giữ code) vì hết yêu cầu cross-border VN; nhưng data minimization vẫn áp dụng khi gửi bên thứ ba.
6. **Audit + truy vết**: mọi tool call + LLM output có vết (DB + Langfuse) cho tranh chấp lâm sàng.
7. **Disclaimer + bác sĩ quyết định cuối**; agent không chẩn đoán/điều trị; `inspect_image_region` đáng tin thấp nhất.
8. **Hạ tầng compliance tier** (Neon Scale HIPAA/SOC2...) — chốt theo yêu cầu.

---

## 9. Danh sách quyết định MỞ cho team (⚠️ chốt sau)
| # | Quyết định | Ghi chú |
|---|---|---|
| 1 | **MDR**: phân loại thiết bị y tế + CE marking | **Chặn go-live lâm sàng** — ưu tiên cao nhất |
| 2 | GDPR lawful basis (explicit consent vs Art 9(2)(h)) | Luật sư EU |
| 3 | DPIA + retention policy + erasure design | Trước go-live |
| 4 | Neon tier (Launch vs Scale HIPAA/SOC2) | Theo yêu cầu compliance |
| 5 | DPA + region EU cho từng provider | Rà soát từng cái |
| 6 | Model Gemini cụ thể + route phần quan trọng + đa ngôn ngữ EU | Benchmark |
| 7 | Reranker + embedding cho hybrid RAG | Benchmark; BGE vs Qwen3 |
| 8 | Nguồn corpus medical guidelines (license) | **Hỏi trước khi crawl** — tôn trọng license |
| 9 | `lookup_medical_ontology`: bảng curated vs API | Mặc định curated cho 7 nhãn |
| 10 | Thời điểm làm `inspect_image_region` (vision) | Sub-phase sau cùng |
| 11 | Thời điểm retraining loop từ annotations | Sau khi có đủ corrections |
| 12 | Vai trò PII detector GĐ1 ở GĐ2 (giữ/đổi/tắt) | |
| 13 | UX canvas chỉnh bbox (undo/redo, phím tắt) | |

---

*Living spec. Mọi thay đổi guardrails (mục 6.3) / ranh giới dữ liệu (mục 4) / phạm vi pháp lý (mục 8) cần xác nhận product owner. KHÔNG go-live lâm sàng EU trước khi MDR + DPIA + lawful basis xong.*
