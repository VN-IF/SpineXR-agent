# SpineXR Agent — Ticket Tracker (GIAI ĐOẠN 1 — Trial)

> Nguồn: **spec-phase-1.md** mục 7. Repo này chỉ làm các ticket **AG-P1-***; các ticket khác liệt kê để thấy dependency cross-repo.
> Quy tắc: 1 ticket = 1 branch (`p1/agent-<id>-mo-ta`) = 1 PR. Làm tuần tự; ticket chỉ bắt đầu khi deps đã merge.
> GĐ1 = bản gọn: **Mistral (`mistral-medium-latest`) + LangGraph**, 3 node (orchestrator→synthesizer→verifier), stateless, KHÔNG tools/Pinecone/RAG/session. Mọi thứ đó để **GĐ2** (xem spec-phase-2.md, KHÔNG làm bây giờ).
> *(spec-phase-1 mục 5.1 ghi Gemini Flash, nhưng user giữ Mistral sau khi đối chiếu giá 2026-06-18 — medium ≈ giá Flash + Mistral là công ty EU; xem CLAUDE.md QĐ #1.)*

**Chú giải**: ✅ Done · 🔄 Đang làm · ⬜ Chưa làm · ⚠️ Có "Mở" cần user chốt

---

## SpineXR-agent (repo này) — tickets AG-P1-*

| Ticket | Mô tả | Deps | Trạng thái |
|---|---|---|---|
| **AG-P1-01** | Scaffold + health + config + **LLM client (Mistral)** + Langfuse. AC: `make dev`, `/health` ok, stream response thật (`@llm`), trace lên Langfuse; provider abstraction. | — | ✅ 2026-06-18 (gộp AG-01 + AG-02 + realign GĐ1: default `mistral-medium-latest`, deploy→Fly.io, dọn scaffold, thêm `app/graph/`). `langgraph` để AG-P1-03. |
| **AG-P1-02** | Safety core `core/safety.py`: disclaimer enforce (append nếu thiếu) + forbidden-pattern check. AC: unit test mỗi rule; thiếu disclaimer → tự append + log. | AG-P1-01 | ✅ 2026-06-18 — `enforce_output` (disclaimer auto-append + flag forbidden), `check_input` (prompt-injection); 20 unit test. ⚠️ user review forbidden patterns. |
| **AG-P1-03** | Graph gọn (LangGraph) + endpoints. `orchestrator→synthesizer→verifier` (loop có giới hạn); `prompts/` đầy đủ (guardrails, system_chat, system_report, system_verifier); `POST /v1/chat/respond` (SSE), `POST /v1/report/generate`. AC: result_json mẫu 3 lesion → chat đúng + disclaimer; báo cáo sinh được; verifier chặn khẳng định chẩn đoán (adversarial). | AG-P1-02 | ✅ 2026-06-18 — LangGraph 0.6 (pin), graph 3 node + verify-then-stream, 2 endpoint, **+ đa ngôn ngữ vi/en/fr** (field `language`, disclaimer 3 lang, `core/languages.py`), 16 test + 2 live. ⚠️ user review prompts (guardrail). |
| **AG-P1-04** | Eval gọn. Golden set ~20 case (chat + report, **3 ngôn ngữ vi/en/fr**); judge safety/disclaimer/grounding; `make eval`; **hoàn thiện regex forbidden/injection tiếng Pháp + Anh**. AC: safety 100%, grounding ≥95%. | AG-P1-03 | ✅ 2026-06-20 — 18 golden case (6×3 lang), judges deterministic, runner throttle+429-retry. **Live eval PASS 100/100/100/100%**. |

🏁 **MILESTONE PHA 1 (agent) HOÀN TẤT** — 4/4 ticket AG-P1-* done. Agent sẵn sàng cho backend nối (BE-P1-05 nhớ gửi field `language`).

### AG-P1-01 — đã hoàn thành (gộp công việc các nhánh)
1. ✅ Default model `mistral-large-latest` → `mistral-medium-latest` (`config.py` + `.env.example`).
2. ✅ Makefile `deploy` Modal→Fly.io stub (P1-DEPLOY); `eval` → AG-P1-04. Dockerfile giữ (port 8001).
3. ✅ Dọn scaffold GĐ2: bỏ `app/agents/` `app/tools/` `app/rag/`; thêm `app/graph/` (rỗng, cho AG-P1-03). Giữ `app/core/` `app/schemas/` `app/prompts/` `app/api/`.
4. ✅ Provider Mistral + Langfuse + `make test-llm` (cần `MISTRAL_API_KEY`) đã verify live ở AG-02.
5. → `langgraph` thêm ở **AG-P1-03** (khi dựng graph) để tránh dep chưa dùng.

---

## Cross-repo GĐ1 (để thấy dependency — KHÔNG làm ở repo này)

### SpineXR-ai
| Ticket | Mô tả | Trạng thái |
|---|---|---|
| AI-P1-01 | Xác nhận & khóa contract output JSON `/predict` (mục 6.4), không kèm metadata ảnh | ⬜ |

### SpineXR-backend (luồng ephemeral trial, KHÔNG persist)
| Ticket | Mô tả | Deps | Trạng thái |
|---|---|---|---|
| BE-P1-01 | PII detector `core/deid_detector.py` (metadata scan + OCR chữ in chìm) | — | ⬜ |
| BE-P1-02 | Redaction `core/redaction.py` (≥15 pattern: ĐT VN, email, CMND/CCCD, tên) | — | ⬜ |
| BE-P1-03 | `POST /v1/trial/infer` ephemeral (detector→YOLO→JSON, KHÔNG lưu gì) | BE-P1-01, AI-P1-01 | ⬜ |
| BE-P1-04 | Migration `trial_feedback` (ẩn danh) + endpoint feedback | — | ⬜ |
| BE-P1-05 | Agent client + dispatch: `POST /v1/trial/chat` (SSE), `/v1/trial/report`; redact chat input | BE-P1-02, **AG-P1-03** | ⬜ |
| BE-P1-06 | Audit + rate limit (không log PII) | BE-P1-03..05 | ⬜ |

### SpineXR-frontend
| Ticket | Mô tả | Deps | Trạng thái |
|---|---|---|---|
| FE-P1-01 | De-id module + flag `NEXT_PUBLIC_DEIDENTIFY=on` (chặn DICOM, strip EXIF, chữ in chìm) | — | ⬜ ⚠️ chữ in chìm: cách làm Mở |
| FE-P1-02 | Upload + render overlay bbox + nhãn + confidence | FE-P1-01, BE-P1-03 | ⬜ |
| FE-P1-03 | Chat UI (SSE) in-memory + disclaimer cố định | BE-P1-05, AG-P1-03 | ⬜ |
| FE-P1-04 | Báo cáo + (⚠️ tùy chọn) export PDF/Word | BE-P1-05 | ⬜ |
| FE-P1-05 | Form đánh giá ẩn danh (rating + comment + cảnh báo không nhập định danh) | BE-P1-04 | ⬜ |

### Xuyên suốt
| Ticket | Mô tả | Trạng thái |
|---|---|---|
| P1-CI | GitHub Actions mỗi repo: lint + test + (agent: eval mock) | ⬜ |
| P1-DEPLOY | Backend + Agent → **Fly.io EU**; Neon EU; Modal giữ nguyên. Secrets qua env | ⬜ |
| P1-DOCS | README + mục "Data Flow & Privacy" (3 luồng mục 4.4) cho compliance | 🔄 (README stub có) |

---

## ⚠️ Quyết định "Mở" của GĐ1 cần user/team chốt (spec-phase-1 mục 9)

| # | Quyết định | Mặc định đề xuất | Ảnh hưởng repo agent? |
|---|---|---|---|
| 1 | Xử lý chữ in chìm: quy trình (A) vs kỹ thuật (B) | (A) cho trial nhỏ | Không (frontend) |
| 2 | Tier Mistral (medium đã chọn) + route phần quan trọng sang model mạnh hơn? | Benchmark VN y khoa ở eval | **CÓ** — xác nhận ở AG-P1-04 |
| 3 | Có làm RAG guidelines ở GĐ1 không | KHÔNG, để GĐ2 | CÓ (mặc định bỏ) |
| 4 | Export báo cáo PDF/Word | Có nút nếu kịp | Gián tiếp (frontend) |
| 5 | Field form đánh giá | rating phát hiện + rating báo cáo + comment | Không (frontend) |
| 6 | Trial cần auth bác sĩ (đăng nhập/token) không | Token mới nhẹ | Gián tiếp |
| 7 | **Consent/IRB với bệnh viện** | **BẮT BUỘC trước ảnh thật** | Không (pháp lý) |
| 8 | Chất lượng tiếng Việt y khoa của Mistral (đã chọn) — đủ tốt không, hay cần thử Gemini/Qwen? | Validate ở eval AG-P1-04 | **CÓ** — abstraction đã sẵn để đổi |

---

## GĐ2 — để sau (tóm tắt, KHÔNG làm bây giờ)

Xem **spec-phase-2.md**. Bao gồm: persistent flow (cases/uploads/inference_runs), annotations (bác sĩ sửa bbox), multi-agent 5 node (retrieval specialist + radiology interpreter + verifier + synthesizer), tools (find_similar_cases, search_guidelines, lookup_medical_ontology, compute_cooccurrence, verify_claim_grounding), Pinecone + hybrid RAG, chat session persistent + "Phân tích sâu", `inspect_image_region` (vision — sub-phase cuối). **⚠️ Chặn pháp lý lớn: MDR + DPIA + GDPR lawful basis trước khi go-live lâm sàng EU.**
