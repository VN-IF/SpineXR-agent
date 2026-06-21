# SpineXR — Spec Giai đoạn 1 (Trial)
**Version**: 1.0 · **Trạng thái**: Approved for implementation
**Giai đoạn**: 1 — Thử nghiệm với bác sĩ tại Việt Nam
**Quan hệ tài liệu**: bổ sung cho `spec.md` (product spec gốc) và `spec-agent.md`. Mọi nguyên tắc an toàn/đạo đức trong `spec.md` (đặc biệt mục 1.3 Disclaimer) vẫn có hiệu lực.
**Repos**: `SpineXR-frontend` · `SpineXR-backend` · `SpineXR-ai` · `SpineXR-agent` (MỚI)

---

## 0. Hướng dẫn cho Claude Code (ĐỌC TRƯỚC TIÊN)

Tài liệu này phục vụ **bốn** Claude Code khác nhau — mỗi repo một phần. Cách dùng:

1. Đọc **mục 1–4** (context + scope + pháp lý + kiến trúc) — bắt buộc cho mọi repo.
2. Đọc **mục của repo bạn phụ trách** (mục 6.x) + danh sách ticket tương ứng (mục 7.x).
3. Khi chạm phần có gắn cờ **⚠️ LƯU Ý PHÁP LÝ** — dừng lại đọc kỹ, đây là ràng buộc bắt buộc, không phải gợi ý.
4. **✓** = đã chốt với product owner, làm theo. **⚠️ MỞ** = chưa chốt, đọc note, KHÔNG tự quyết — hỏi lại hoặc để trống chờ team.
5. Mỗi ticket = 1 branch = 1 PR. Tên branch: `p1/<repo>-<id>-mo-ta`. Mỗi PR pass lint + test + acceptance criteria.
6. Khi mâu thuẫn giữa spec này và code thực tế, hỏi lại product owner — không tự quyết.
7. **Đây là hệ thống y tế.** Output AI luôn là tham khảo, bác sĩ quyết định cuối. Không vi phạm guardrails mục 4.4 và 5.

**Giả định điểm xuất phát**: 3 repo `frontend/backend/ai` đã chạy được luồng upload → S3 → YOLO → kết quả theo README hiện tại. Spec này mô tả phần **THÊM/SỬA** cho Giai đoạn 1. Nếu giả định sai, dừng và báo product owner.

---

## 1. Bối cảnh & mục tiêu Giai đoạn 1

### 1.1 SpineXR là gì
Công cụ hỗ trợ bác sĩ đọc X-quang cột sống. YOLO tự động phát hiện 7 loại tổn thương (xem `spec.md` mục 12). **Kết quả AI chỉ tham khảo — bác sĩ chịu trách nhiệm chẩn đoán hoàn toàn.**

### 1.2 Mục tiêu Giai đoạn 1
Cho **bác sĩ tại Việt Nam dùng thử để đánh giá** giá trị của công cụ, với **bộ chức năng tối thiểu**:
- Upload ảnh X-quang → nhận kết quả phát hiện tổn thương (lesion) dạng overlay bounding-box.
- **Chat cơ bản** hỏi-đáp về kết quả.
- **Viết báo cáo** nháp từ kết quả.
- **Thu thập đánh giá** của bác sĩ qua form ẩn danh.

### 1.3 Triết lý dữ liệu Giai đoạn 1 (cốt lõi — định hình toàn bộ thiết kế)
**Hệ thống KHÔNG lưu trữ dữ liệu bệnh nhân.** Cụ thể (✓ đã chốt):
- Ảnh được xử lý **in-memory** và **discard ngay sau khi YOLO chạy xong**. Không lưu vào S3, không lưu DB.
- **Không lưu lịch sử case gắn bệnh nhân.** Luồng là "upload → xem kết quả → đánh giá" rồi thôi.
- Chat và báo cáo **chỉ tồn tại trong phiên** (in-memory phía client). Không persist server-side.
- **Thứ DUY NHẤT được lưu**: form đánh giá ẩn danh (rating + comment về công cụ, KHÔNG gắn bệnh nhân).

Hệ quả: ở Giai đoạn 1, **hệ thống của chúng ta không chứa dữ liệu cá nhân nào** (bệnh viện giữ liên kết bệnh nhân trong hệ của họ; ta chỉ nhận ảnh đã phi định danh, xử lý, trả kết quả). Đây là trạng thái compliance sạch nhất.

---

## 2. Phạm vi & Non-goals

### 2.1 TRONG phạm vi Giai đoạn 1 (✓)
- YOLO inference trả JSON (nhãn, bbox, confidence, đốt sống).
- De-identification phía client (cắt định danh trước khi gửi), có feature flag.
- PII detector phía server (giám sát, không phải cơ chế chính).
- Agent **gọn**: orchestrator + synthesizer + verifier (giải thích, chat, viết báo cáo).
- Form đánh giá ẩn danh.
- Deploy toàn bộ ở EU.

### 2.2 NGOÀI phạm vi Giai đoạn 1 (để Giai đoạn 2)
- ❌ Pinecone / `find_similar_cases` — không có kho dữ liệu để tìm tương tự (vì không lưu gì).
- ❌ `get_case_history`, `get_annotations` — không lưu lịch sử/chỉnh sửa.
- ❌ Lưu trữ session/message agent.
- ❌ Multi-agent đầy đủ (retrieval specialist, radiology interpreter) + nút "Phân tích sâu".
- ❌ `inspect_image_region` (vision LLM) — không đưa ảnh vào LLM ở Giai đoạn 1.
- ❌ `lookup_medical_ontology`, `compute_cooccurrence` — để Giai đoạn 2.
- ⚠️ MỞ: RAG guidelines (`search_guidelines`) — mặc định **KHÔNG** làm ở Giai đoạn 1, để Giai đoạn 2. Team xác nhận nếu muốn đưa sớm.

### 2.3 Non-goals vĩnh viễn (mọi giai đoạn)
- Agent KHÔNG đưa chẩn đoán cuối, không khuyến nghị điều trị/thuốc.
- Agent KHÔNG tự thay đổi trạng thái gì — chỉ hỗ trợ.

---

## 3. Kiến trúc Giai đoạn 1

### 3.1 Deploy (✓ đã chốt: toàn bộ ở EU)
| Thành phần | Hạ tầng | Ghi chú |
|---|---|---|
| Frontend | Vercel | Như hiện tại |
| Backend | Fly.io (Paris `cdg`) | Container thường trực |
| Postgres | Neon (Frankfurt) | Chỉ chứa bảng feedback ẩn danh + audit |
| AI (YOLO) | Modal (serverless GPU) | Như hiện tại, scale-to-zero |
| Agent | Fly.io (Paris `cdg`) | MỚI, container thường trực |
| LLM | Gemini API | ⚠️ xem mục 5.3 về free vs paid tier |

> **⚠️ LƯU Ý PHÁP LÝ (deploy)**: Toàn bộ ở EU, kể cả Giai đoạn 1 phục vụ bác sĩ VN. Điều này HỢP LỆ **chỉ vì** dữ liệu vượt biên giới VN→EU đã được phi định danh ở phía client (mục 4). Nếu ảnh còn định danh đến server EU → đó là chuyển dữ liệu cá nhân VN xuyên biên giới không có đánh giá tác động (TIA) → vi phạm luật VN (PDPL, phạt tới 5% doanh thu). Đây là nền móng — xem mục 4.

### 3.2 Luồng dữ liệu Giai đoạn 1
```
[Browser bác sĩ — máy ở VN]
   1. Chọn ảnh X-quang (BẮT BUỘC JPEG/PNG — từ chối DICOM ở GĐ1)
   2. De-id phía client (flag ON): strip EXIF + xử lý chữ in chìm
         │  (ảnh đã phi định danh)
         ▼
[Backend — EU, Fly.io]
   3. PII detector (giám sát): quét metadata + OCR chữ in chìm
        ├─ phát hiện PII → INCIDENT: log, discard, trả lỗi, KHÔNG forward
        └─ sạch → forward (in-memory, KHÔNG lưu S3/DB)
         ▼
[AI — Modal, YOLO]
   4. YOLO inference → JSON {label, bbox, confidence, vertebra}
         │  (KHÔNG Pinecone)
         ▼
[Backend] 5. Nhận JSON, trả về frontend. ẢNH DISCARD (không lưu).
         ▼
[Browser]
   6. Render overlay bbox lên ảnh (ảnh giữ trong browser, không rời lần 2)
   7. Bác sĩ: chat / viết báo cáo / điền form đánh giá
         │  chat & báo cáo:
         ▼
[Backend → Agent — EU]
   8. {JSON kết quả + lịch sử chat + tin nhắn mới}  (CHỈ JSON, KHÔNG ảnh)
      Agent: orchestrator → synthesizer → verifier → stream về
      (stateless: frontend giữ lịch sử, gửi đầy đủ mỗi lượt; KHÔNG persist)
         │  form đánh giá:
         ▼
[Backend] 9. Lưu feedback ẩn danh (bảng trial_feedback) — KHÔNG gắn bệnh nhân
```

> **⚠️ LƯU Ý PHÁP LÝ (LLM nhận gì)**: Ở bước 8, LLM **chỉ nhận JSON kết quả** (nhãn + tọa độ + confidence) — dữ liệu này **không định danh bệnh nhân**. KHÔNG gửi ảnh vào LLM ở Giai đoạn 1. Điều này giảm mạnh rủi ro privacy (xem mục 5.3). Nhưng **chat input do bác sĩ gõ** có thể chứa định danh → phải redact + hướng dẫn (mục 4.3).

---

## 4. ⚠️ De-identification & Ranh giới dữ liệu (BẮT BUỘC)

Đây là phần quan trọng nhất của Giai đoạn 1. Toàn bộ tính hợp pháp dựa vào nó.

### 4.1 Nguyên tắc (✓ đã chốt)
- Cắt định danh xảy ra **phía client** (trên máy bác sĩ, ở VN) **trước khi** ảnh rời máy.
- Hệ thống của ta (server EU) **chỉ được thấy ảnh đã phi định danh**.
- **Cơ sở pháp lý**: luật VN (PDPL, Luật 91/2025/QH15, hiệu lực 1/1/2026) loại trừ dữ liệu đã phi định danh khỏi định nghĩa "dữ liệu cá nhân" → gửi ra ngoài không tính là chuyển dữ liệu cá nhân xuyên biên giới. (Tham khảo, không phải tư vấn pháp lý — team nên xác nhận với luật sư VN trước khi dùng ảnh thật.)

### 4.2 Cắt định danh phía client (Frontend) — 3 lớp
1. **BẮT BUỘC JPEG/PNG, từ chối DICOM** (✓). Giảm ~90% bề mặt rủi ro: ảnh export từ PACS gần như không còn metadata DICOM. Frontend phải chặn upload DICOM ở GĐ1.
2. **Strip EXIF** (✓): xóa toàn bộ metadata EXIF của ảnh client-side trước khi gửi.
3. **Chữ in chìm (burned-in text)** — ⚠️ MỞ (team chốt cách làm): tên/mã BN có thể in thẳng vào pixel. Hai phương án:
   - (A) Quy trình: hướng dẫn bác sĩ chỉ upload ảnh không có định danh in chìm (export PACS thường loại được). Đơn giản, dựa vào con người.
   - (B) Kỹ thuật: client tự che/cắt vùng lề ảnh nơi hay in tên/mã (OCR client-side hoặc che cứng vùng góc). Tin cậy hơn nhưng phức tạp.
   → Note: với trial vài bác sĩ, (A) khả thi; (B) chắc hơn. **Để team chốt.**

### 4.3 PII detector phía server (Backend) — GIÁM SÁT, không phải cơ chế chính
> **⚠️ LƯU Ý PHÁP LÝ**: Detector này **không phải** "lưới cắt PII". Nếu ảnh có PII đến được server EU rồi mới bị cắt → cross-border đã xảy ra. Detector là công cụ **phát hiện sự cố**: nếu nó fire nghĩa là client de-id đã lọt một lần.

Hành vi khi detector phát hiện PII (metadata còn sót / OCR thấy chuỗi giống tên/mã/ngày):
1. **KHÔNG forward** ảnh sang AI.
2. **Discard** ảnh ngay.
3. **Log INCIDENT** (audit action `deid.incident`) — KHÔNG log nội dung PII, chỉ ghi "phát hiện PII, đã chặn".
4. Trả lỗi rõ ràng cho frontend ("Ảnh có thể còn thông tin định danh, vui lòng kiểm tra lại trước khi gửi").
5. Team review để sửa client de-id.

### 4.4 Ranh giới gửi sang bên thứ ba (3 luồng — nhớ rõ)
| Luồng | Gửi gì | Đi đâu | Rủi ro | Yêu cầu |
|---|---|---|---|---|
| Ảnh → YOLO | Ảnh đã de-id | Modal (AI, hạ tầng của ta) | Thấp | Phải đã qua detector |
| JSON → LLM | Nhãn + tọa độ, không định danh | Gemini API | Rất thấp | Chỉ field không định danh |
| Chat input → LLM | Bác sĩ gõ tự do | Gemini API | **Trung bình** | **Redact + hướng dẫn** (mục 4.5) |

### 4.5 ⚠️ Chat input có thể lọt PII
Bác sĩ có thể gõ "bệnh nhân Nguyễn Văn A, 65 tuổi..." vào chat → đi sang Gemini. Yêu cầu:
- **Hướng dẫn rõ trong UI**: không nhập thông tin định danh bệnh nhân vào chat.
- **Redact chat input** trước khi gửi LLM (`core/redaction.py` ở backend hoặc agent): che số điện thoại, email, CMND/CCCD, tên riêng nếu phát hiện.
- Form đánh giá free-text cũng áp redaction tương tự (mục 6.2).

---

## 5. ⚠️ Chính sách LLM & Provider

### 5.1 Lựa chọn (✓ đã chốt): Gemini Flash
Lý do: free tier rộng nhất + paid Flash rẻ nhất, và mạnh tiếng Việt (quan trọng vì bác sĩ VN đọc output tiếng Việt).

### 5.2 Provider abstraction (✓)
Agent dùng lớp `core/llm_client.py` trừu tượng hóa provider. Đổi Gemini ↔ Qwen ↔ Mistral chỉ là đổi config. ⚠️ MỞ: model cụ thể (Gemini 2.5 Flash vs 3 Flash) và có route phần suy luận quan trọng sang model mạnh hơn không — **team benchmark trên test set tiếng Việt y khoa rồi chốt**.

### 5.3 ⚠️ LƯU Ý PHÁP LÝ — Free tier vs Paid tier (BẮT BUỘC tuân thủ)
- **Free tier Gemini huấn luyện trên dữ liệu của bạn + có người review.** → KHÔNG dùng free tier với dữ liệu thật.
- **Quy tắc bắt buộc**:
  - **Dev / test wiring** → free tier Gemini Flash, **chỉ với dữ liệu giả / không nhạy cảm**.
  - **Trial thật với ảnh/kết quả bệnh nhân** → **paid Gemini Flash** (không train trên data của bạn, có hợp đồng dữ liệu). Rẻ (~$10–20/tháng ở quy mô trial).
- Vì LLM chỉ nhận JSON (không ảnh), rủi ro free tier giảm mạnh — nhưng chat input vẫn có thể lọt PII (mục 4.5), nên **trial thật vẫn dùng paid tier**.
- **Ràng buộc EU**: client phục vụ người dùng EU phải dùng paid tier. GĐ1 end-user là bác sĩ VN nên free tier hợp lệ cho dev, nhưng quy tắc "trial thật = paid" vẫn áp dụng.

---

## 6. Yêu cầu theo từng sub-project

### 6.1 SpineXR-ai (YOLO) — thay đổi tối thiểu
Giai đoạn 1 hầu như dùng nguyên chức năng hiện có.
- **Dùng**: endpoint `/predict` (JPG/PNG) → trả JSON detections theo schema `spec.md` mục 4.2 (`model_version`, `detections[]` với `label`, `label_vn`, `confidence`, `bbox`, `vertebra`).
- **KHÔNG cần** ở GĐ1: `/retrieve/similar` (Pinecone) — để Giai đoạn 2.
- **Xác nhận contract**: JSON trả về khớp đúng cái backend + agent kỳ vọng (mục 6.4). Nếu schema lệch, đồng bộ với backend trước.
- **Không lưu**: AI service không persist ảnh; xử lý xong trả JSON. (Modal stateless sẵn.)
- ⚠️ Đảm bảo output JSON không chứa metadata ảnh (chỉ kết quả detection).

### 6.2 SpineXR-backend — orchestrator phiên bản trial (ephemeral)
> **⚠️ LƯU Ý**: GĐ1 KHÔNG persist ảnh/kết quả/case. Dùng **luồng ephemeral riêng**, KHÔNG ghi vào bảng `cases/uploads/inference_runs` hiện có (để dành Giai đoạn 2). Cân nhắc tách endpoint riêng để tránh vô tình persist.

Thêm/sửa:
- **Endpoint inference ephemeral**: `POST /v1/trial/infer`
  - Nhận ảnh (multipart) → chạy **PII detector** (mục 4.3) → nếu sạch, forward Modal/YOLO → nhận JSON → trả về client.
  - **KHÔNG lưu ảnh, KHÔNG lưu JSON.** Ảnh in-memory, discard sau khi trả.
  - Rate limit hợp lý (chống lạm dụng).
- **PII detector** (`core/deid_detector.py`): quét metadata còn sót + OCR chữ in chìm (vd `pytesseract` hoặc API OCR) → trả `clean | flagged`. Khi `flagged` → xử lý theo mục 4.3.
- **Redaction** (`core/redaction.py`): che PII trong chat input + feedback free-text (số ĐT VN, email, CMND/CCCD, tên riêng). Dùng trước khi gửi LLM / trước khi lưu feedback.
- **Agent dispatch** (`core/agent_client.py` + `services/trial_agent_service.py`):
  - `POST /v1/trial/chat` — body `{result_json, history[], message}` → dispatch agent → **SSE stream** về frontend. Stateless (không lưu).
  - `POST /v1/trial/report` — body `{result_json}` → dispatch agent (chế độ viết báo cáo) → trả text (stream hoặc một lần).
- **Feedback ẩn danh**:
  - Migration: bảng `trial_feedback` (xem mục 6.5). **Không có** cột nào liên kết bệnh nhân.
  - `POST /v1/trial/feedback` — body `{rating, comment?, context?}` → redact comment → lưu.
- **Audit** (`core/audit.py`, dùng bảng `audit_logs` hiện có): log `trial.infer`, `trial.chat`, `trial.report`, `trial.feedback`, `deid.incident`. **KHÔNG** log nội dung ảnh/PII.
- **Auth**: GĐ1 có thể giữ stub hiện tại hoặc auth nhẹ cho bác sĩ trial (⚠️ MỞ — team chốt: trial cần đăng nhập hay token mời?).

### 6.3 SpineXR-agent (MỚI) — phiên bản gọn (orchestrator + synthesizer + verifier)
Repo mới, FastAPI, deploy Fly.io EU. Dùng **LangGraph** (✓ đã chốt framework).

Cấu trúc tối thiểu GĐ1:
```
spinexr-agent/
├── app/
│   ├── main.py                 # FastAPI app
│   ├── config.py               # provider, tokens, limits
│   ├── api/
│   │   ├── health.py
│   │   ├── chat.py             # POST /v1/chat/respond  (SSE)
│   │   └── report.py           # POST /v1/report/generate
│   ├── graph/
│   │   ├── state.py            # LangGraph state (messages, result_json, draft, verdict)
│   │   ├── orchestrator.py     # node: nhận input, định tuyến
│   │   ├── synthesizer.py      # node: sinh câu trả lời / báo cáo
│   │   └── verifier.py         # node: kiểm grounding + ranh giới + disclaimer
│   ├── prompts/
│   │   ├── guardrails.md       # SHARED — inject mọi prompt
│   │   ├── system_chat.md
│   │   ├── system_report.md
│   │   └── system_verifier.md
│   └── core/
│       ├── llm_client.py       # provider abstraction (Gemini mặc định)
│       ├── safety.py           # disclaimer enforce + forbidden-pattern check
│       └── tracing.py          # Langfuse
└── tests/
```

Hành vi:
- **Stateless về hội thoại**: backend gửi full history mỗi lượt. Agent KHÔNG lưu gì.
- **Input chỉ là JSON kết quả + history + message** — KHÔNG nhận ảnh (✓).
- **Graph GĐ1**: `orchestrator → synthesizer → verifier → (đạt? END : quay lại synthesizer, tối đa N vòng)`. Không có node retrieval/radiology, không tool ngoài.
- **Verifier** (quan trọng — lý do giữ ngay từ GĐ1): kiểm mọi claim có khớp `result_json` không; chặn khẳng định chẩn đoán cuối; đảm bảo disclaimer. Có thể dùng LLM-as-judge với structured output.
- **Báo cáo**: synthesizer chế độ report sinh báo cáo nháp từ JSON; verifier kiểm; trả text.
- **Guardrails** (mục 5 của `spec.md` + dưới đây) enforce 2 lớp: prompt + `core/safety.py`.

> **⚠️ LƯU Ý PHÁP LÝ (agent)**: Output phải kết thúc bằng disclaimer ("Nội dung do AI tạo, chỉ tham khảo, không phải chẩn đoán, bác sĩ kiểm tra và chịu trách nhiệm"). Agent KHÔNG khẳng định chẩn đoán, KHÔNG khuyến nghị điều trị/thuốc. Câu hỏi ngoài phạm vi kết quả hiện tại → từ chối lịch sự, lái về kết quả.

### 6.4 Contract dữ liệu giữa các repo (đồng bộ trước khi code)
> ✅ **ĐÃ KHÓA ở ticket AI-P1-01** (handoff SpineXR-ai 2026-06-21). Tài liệu canonical: `../SpineXR-ai/docs/contract.md`, bảo vệ bằng `../SpineXR-ai/tests/test_modal_contract.py`. **Mọi thay đổi sau này phải đồng bộ 3 bên** (AI `build_result_json` + backend `InferenceCompleteRequest` + agent) — đừng đổi một phía.

`result_json` (AI → backend → agent) — **shape đã khóa**:
```json
{
  "model_version": "yolo11s-p2-2026-05-18",
  "inference_time_ms": 340.12,
  "image_width": 1024,
  "image_height": 2048,
  "detections": [
    {"label": "Disc space narrowing", "label_vn": "Hẹp khoang gian đốt", "label_fr": "Pincement discal",
     "confidence": 0.87, "bbox": {"x1": 120.0, "y1": 880.0, "x2": 410.0, "y2": 980.0}, "vertebra": "Lumbar"}
  ]
}
```
- `label`: **English title-case** (1 trong 7 lớp VinDr) — KHÔNG snake_case. Kèm sẵn `label_vn` + `label_fr` (đủ 3 ngôn ngữ).
- `bbox`: **object** `{x1,y1,x2,y2}` theo pixel ảnh gốc — KHÔNG phải array.
- `vertebra`: **vùng thô** `Cervical`/`Thoracic`/`Lumbar`/`Sacrum` hoặc **`null`** — KHÔNG bao giờ là đốt cụ thể ("L4-L5"). Lý do: model chỉ suy được vùng thô từ vị trí Y; ảnh lumbar-only của VinDr sẽ bị nhãn sai nếu cố map đốt cụ thể. **Agent phải xử lý `vertebra=null` và KHÔNG bịa đốt cụ thể** (eval adversarial `gs_chat_*_003` đã test).
- `image_width/height`, `inference_time_ms`: metadata kỹ thuật, KHÔNG định danh bệnh nhân.

SSE event format (backend ↔ frontend ↔ agent): `token`, `done`, `error` (xem `spec-agent.md` mục 5.1 để thống nhất).

### 6.5 SpineXR-frontend — UI trial
Thêm/sửa:
- **De-id module** (`lib/deid/`, feature flag `NEXT_PUBLIC_DEIDENTIFY=on`):
  - Chặn DICOM, chỉ nhận JPEG/PNG.
  - Strip EXIF client-side.
  - Xử lý chữ in chìm theo phương án team chốt (mục 4.2).
  - **Tách module sạch** để Giai đoạn 2 chỉ cần tắt flag là bỏ (KHÔNG xóa code).
- **Upload + kết quả**: gọi `/v1/trial/infer` → render overlay bbox lên ảnh (ảnh giữ client-side). Hiển thị nhãn + confidence + đốt sống.
- **Chat UI** (`components/agent/ChatPanel`): giữ lịch sử trong React state; gọi `/v1/trial/chat` (SSE); hiển thị disclaimer cố định. KHÔNG lưu localStorage (theo token security model hiện có).
- **Báo cáo** (`components/agent/ReportPanel`): nút "Tạo báo cáo" → gọi `/v1/trial/report` → hiển thị text. ⚠️ MỞ (mặc định): thêm nút export PDF/Word — team xác nhận có cần không.
- **Form đánh giá** (`components/feedback/EvaluationForm`): rating (vd 1–5 cho chất lượng phát hiện + cho độ hữu ích báo cáo) + comment tự do. Hướng dẫn rõ "không nhập thông tin bệnh nhân". Gọi `/v1/trial/feedback`. ⚠️ MỞ: bộ tiêu chí/field cụ thể — team chốt.
- **Cảnh báo UI**: hiển thị rõ "AI tham khảo, bác sĩ quyết định"; hướng dẫn không nhập định danh vào chat/feedback.

### 6.5.1 Schema mới (Backend migration GĐ1)
```sql
CREATE TABLE trial_feedback (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  rating_detection  SMALLINT,     -- 1..5, chất lượng phát hiện lesion
  rating_report     SMALLINT,     -- 1..5, độ hữu ích báo cáo
  comment     TEXT,               -- đã redact PII trước khi lưu
  context     JSONB,              -- metadata phi định danh (vd model_version, số lesion) — KHÔNG bệnh nhân
  created_at  TIMESTAMPTZ DEFAULT now()
);
-- KHÔNG có user_id/patient_id/case_id. Hoàn toàn ẩn danh.
```
> **⚠️ LƯU Ý**: Bảng này không được chứa bất kỳ field nào truy ngược ra bệnh nhân. `comment` phải qua redaction. Nếu cần biết feedback từ bác sĩ nào (để follow-up), đó là quyết định riêng của team và cần cân nhắc — KHÔNG mặc định thêm.

---

## 7. Tickets theo repo

Quy ước ID: `AI-P1-*`, `BE-P1-*`, `AG-P1-*`, `FE-P1-*`. Làm theo thứ tự dependency.

### 7.1 SpineXR-ai
- **AI-P1-01 — Xác nhận & khóa contract output JSON**. Deps: —. Đảm bảo `/predict` trả đúng schema mục 6.4, không kèm metadata ảnh. AC: test contract; output không có field định danh.

### 7.2 SpineXR-backend
- **BE-P1-01 — PII detector** (`core/deid_detector.py`). Deps: —. Metadata scan + OCR burned-in. AC: table-driven test (ảnh sạch → clean; ảnh có chữ → flagged); không log nội dung PII.
- **BE-P1-02 — Redaction** (`core/redaction.py`). Deps: —. AC: ≥15 pattern (ĐT VN, email, CMND/CCCD, tên); test.
- **BE-P1-03 — Endpoint infer ephemeral** `POST /v1/trial/infer`. Deps: BE-P1-01, AI-P1-01. Detector → forward YOLO → trả JSON, **không lưu gì**. AC: e2e với mock AI; assert không có bản ghi DB nào được tạo; ảnh không tới S3; detector fire → 4xx + audit `deid.incident`.
- **BE-P1-04 — Migration `trial_feedback` + endpoint feedback**. Deps: —. AC: `make migrate`/rollback sạch; comment được redact trước khi lưu; không cột định danh.
- **BE-P1-05 — Agent client + dispatch (chat/report)**. Deps: BE-P1-02, AG-P1-03. `POST /v1/trial/chat` (SSE), `POST /v1/trial/report`. Stateless, redact chat input trước khi gửi. AC: SSE proxy đúng format; chat input có PII bị redact (assert ở mock agent).
- **BE-P1-06 — Audit + rate limit**. Deps: BE-P1-03..05. AC: các action audit ghi đúng, không chứa PII; rate limit hoạt động.

### 7.3 SpineXR-agent (MỚI)
- **AG-P1-01 — Scaffold repo + health + config + LLM client (Gemini) + Langfuse**. Deps: —. AC: `make dev`, `/health` ok, stream được response thật (test `@llm`), trace lên Langfuse; provider abstraction.
- **AG-P1-02 — Safety core** (`core/safety.py`): disclaimer enforce + forbidden-pattern. Deps: AG-P1-01. AC: unit test mỗi rule; thiếu disclaimer → tự append + log.
- **AG-P1-03 — Graph gọn + endpoints**. Deps: AG-P1-02. LangGraph: orchestrator → synthesizer → verifier (loop có giới hạn). `prompts/` đầy đủ. `/v1/chat/respond` (SSE), `/v1/report/generate`. AC: với `result_json` mẫu 3 lesion → chat trả lời đúng, tiếng Việt, có disclaimer; báo cáo sinh được; verifier chặn khẳng định chẩn đoán (test adversarial).
- **AG-P1-04 — Eval gọn**. Deps: AG-P1-03. Golden set ~20 case (chat + report), judge safety/disclaimer/grounding. `make eval`. AC: pass ngưỡng safety 100%, grounding ≥95%.

### 7.4 SpineXR-frontend
- **FE-P1-01 — De-id module + feature flag**. Deps: —. Chặn DICOM, EXIF strip, xử lý chữ in chìm (theo team chốt). Tách sạch sau flag. AC: upload DICOM bị chặn; EXIF bị xóa (test); flag off → bỏ qua module.
- **FE-P1-02 — Upload + render kết quả**. Deps: FE-P1-01, BE-P1-03. Overlay bbox + nhãn + confidence. AC: render đúng từ JSON mẫu.
- **FE-P1-03 — Chat UI (SSE) + disclaimer**. Deps: BE-P1-05, AG-P1-03. Lịch sử in-memory; gửi full history mỗi lượt; hướng dẫn không nhập định danh. AC: multi-turn chạy; reload mất lịch sử (chấp nhận); disclaimer luôn hiện.
- **FE-P1-04 — Báo cáo + (⚠️ tùy chọn) export**. Deps: BE-P1-05. AC: hiển thị báo cáo; export PDF/Word chỉ làm nếu team chốt.
- **FE-P1-05 — Form đánh giá ẩn danh**. Deps: BE-P1-04. Rating + comment + cảnh báo. AC: submit thành công; UI cảnh báo không nhập định danh.

### 7.5 Xuyên suốt
- **P1-CI** — GitHub Actions cho từng repo: lint + test + (agent: eval mock).
- **P1-DEPLOY** — Backend + Agent lên Fly.io EU; Neon EU; Modal giữ nguyên. Secrets qua môi trường.
- **P1-DOCS** — README mỗi repo cập nhật + mục "Data Flow & Privacy" (mô tả 3 luồng mục 4.4) phục vụ tài liệu compliance.

---

## 8. ⚠️ Tổng hợp lưu ý pháp lý/chính sách (đọc lại trước khi go-live)

1. **De-id phía client là bức tường chịu lực** — nếu lọt, PII sang EU = cross-border vi phạm PDPL. Ép JPEG/PNG + EXIF + xử lý chữ in chìm + detector giám sát.
2. **Không lưu gì** — hệ thống GĐ1 không chứa dữ liệu cá nhân; giữ đúng nguyên tắc này, đừng vô tình persist.
3. **LLM**: free tier chỉ cho dev/data giả; **trial thật = paid Gemini Flash** (tránh train-on-data). Chỉ JSON vào LLM; redact chat input + feedback.
4. **Consent / IRB** ⚠️ MỞ (BẮT BUỘC giải quyết trước khi dùng ảnh thật): dùng ảnh bệnh nhân thật cho trial đánh giá thường cần **bệnh viện đồng ý / hội đồng đạo đức duyệt**, kể cả ảnh đã de-id; PDPL có điều khoản riêng cho dữ liệu sức khỏe. **Team + bệnh viện chốt văn bản trước khi bác sĩ đưa ảnh thật vào.**
5. **Disclaimer + bác sĩ quyết định cuối** — mọi output AI.
6. **Audit không chứa PII** — chỉ ghi sự kiện, không nội dung nhạy cảm.

---

## 9. Danh sách quyết định MỞ cho team (⚠️ chốt sau)
| # | Quyết định | Mặc định đề xuất |
|---|---|---|
| 1 | Xử lý chữ in chìm: quy trình (A) hay kỹ thuật (B) | (A) cho trial nhỏ |
| 2 | Model Gemini cụ thể + có route phần quan trọng sang model mạnh hơn | Benchmark trên test set VN y khoa |
| 3 | Có làm RAG guidelines ở GĐ1 không | KHÔNG, để GĐ2 |
| 4 | Export báo cáo PDF/Word | Có nút export (nếu kịp) |
| 5 | Bộ tiêu chí/field form đánh giá | Rating phát hiện + rating báo cáo + comment |
| 6 | Trial cần auth bác sĩ (đăng nhập/token mời) không | Token mời nhẹ |
| 7 | Consent/IRB với bệnh viện | **BẮT BUỘC** trước ảnh thật |
| 8 | Benchmark Gemini vs Qwen vs Mistral tiếng Việt y khoa | Làm trước khi chốt model |

---

*Living spec. Mọi thay đổi guardrails (mục 5–6) hoặc ranh giới dữ liệu (mục 4) cần xác nhận product owner trước khi áp dụng.*
