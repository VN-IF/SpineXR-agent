# SpineXR Agent — Ticket Tracker

> Nguồn: `spec-agent.md` mục 12. Cập nhật cột **Trạng thái** khi ticket hoàn thành (PR merged).
> Quy tắc: 1 ticket = 1 branch (`ag/AG-XXX-mo-ta-ngan`) = 1 PR. Làm **tuần tự theo pha**, ticket chỉ bắt đầu khi mọi dependency đã merge.
> Sau mỗi 🏁 milestone: dừng lại, demo cho user, chờ xác nhận trước khi sang pha tiếp theo.

**Chú giải**: ✅ Done · 🔄 Đang làm · ⬜ Chưa làm

## PHA 0 — Foundation

| Ticket | Repo | Mô tả | Deps | Trạng thái |
|---|---|---|---|---|
| AG-01 | agent | Scaffold repo: cấu trúc mục 4, app factory, config, /health, Dockerfile, Makefile, ruff+pytest | — | ✅ 2026-06-11 |
| AG-02 | agent | LLM client (**Mistral**) + Langfuse tracing | AG-01 | ✅ 2026-06-13 |
| AG-03 | agent | Backend client (httpx+tenacity) + safety core (disclaimer, injection check) | AG-01 | ⬜ |
| BE-AG-01 | backend | Alembic migration 3 bảng: agent_sessions, agent_messages, agent_tool_calls | — | ⬜ |
| BE-AG-02 | backend | core/agent_client.py + SSE proxy helper + agent_service skeleton | BE-AG-01 | ⬜ |

## PHA 1 — Diagnostic Copilot

| Ticket | Repo | Mô tả | Deps | Trạng thái |
|---|---|---|---|---|
| AG-10 | agent | Copilot agent + prompts (guardrails.md, system_copilot.md) | AG-02, AG-03 | ⬜ |
| AG-11 | agent | POST /v1/copilot/explain (SSE) | AG-10 | ⬜ |
| BE-AG-10 | backend | POST /v1/runs/:id/explain (authorize, session+2 messages, proxy SSE, audit, rate limit 20/h) | BE-AG-02, AG-11 | ⬜ |
| BE-AG-04 | backend | core/redaction.py — PII redaction (phone VN, email, CMND/CCCD, patient_code) | BE-AG-10 | ⬜ |
| FE-AG-10 | frontend | Nút "Giải thích kết quả" + CopilotPanel + useAgentStream + AgentDisclaimer | BE-AG-10 | ⬜ |
| AG-12 | agent | Eval harness v1 + 30 golden cases copilot + judges + `make eval` | AG-10 | ⬜ |

🏁 **Milestone Pha 1**: bác sĩ bấm nút → giải thích tiếng Việt stream về, có disclaimer, audit trail, eval xanh. **DỪNG — demo + chờ user xác nhận.**

## PHA 2 — Multi-modal Reasoning

| Ticket | Repo | Mô tả | Deps | Trạng thái |
|---|---|---|---|---|
| AG-20 | agent | Tool registry (@tool, whitelist per mode) + AgentRunner loop | AG-12 | ⬜ |
| AI-AG-20 | ai | POST /retrieve/similar (embedding → Pinecone query) | — (song song được) | ⬜ |
| BE-AG-20 | backend | Internal endpoints: runs/:id, cases/:id (redacted), audit + case-scope verify | BE-AG-04 | ⬜ |
| AG-21 | agent | Tools: inference (get_run_result, get_case_history, get_annotations) + retrieval (find_similar_cases) | AG-20, AI-AG-20, BE-AG-20 | ⬜ |
| AG-22 | agent | Hybrid RAG guidelines (dense Pinecone + BM25 + bge-reranker) — ⚠️ HỎI USER về corpus trước khi crawl | AG-20 | ⬜ |
| AG-23 | agent | Reasoning agent + endpoint + golden set 20 cases | AG-21, AG-22 | ⬜ |
| BE-AG-21 | backend | POST /v1/runs/:id/analyze (rate limit 10/h, audit agent.analyze) | AG-23 | ⬜ |
| FE-AG-20 | frontend | Nút "Phân tích sâu" + ReasoningPanel + ToolCallBadge | AG-23 | ⬜ |

🏁 **Milestone Pha 2**: agent tự gọi similar cases + guidelines → phân tích có trích nguồn. **DỪNG — demo + chờ xác nhận.**

## PHA 3 — Clinical Chat

| Ticket | Repo | Mô tả | Deps | Trạng thái |
|---|---|---|---|---|
| BE-AG-30 | backend | Session CRUD + messages endpoint + token budget (429) + rate limit 30 msg/h | Pha 2 ✔ | ⬜ |
| AG-30 | agent | Clinical agent multi-turn + golden set 25 hội thoại (≥8 adversarial, safety 100%) | BE-AG-30 | ⬜ |
| FE-AG-30 | frontend | ChatDrawer + MessageList + khôi phục history + thông báo budget | AG-30 | ⬜ |

🏁 **Milestone Pha 3**: chat về case, agent dùng tools, mọi message có vết DB + Langfuse. **DỪNG — demo + chờ xác nhận.**

## PHA 4 — Workflow Suggestions (suggestion-only)

| Ticket | Repo | Mô tả | Deps | Trạng thái |
|---|---|---|---|---|
| AG-40 | agent | Workflow agent — structured JSON suggestions, KHÔNG action tool, golden set 15 cases | Pha 3 ✔ | ⬜ |
| BE-AG-40 | backend | 2 endpoints admin + lưu suggestions + audit | AG-40 | ⬜ |
| FE-AG-40 | frontend | Trang /admin/agent — bảng suggestions, nút Áp dụng/Bỏ qua (admin tự quyết) | AG-40 | ⬜ |

🏁 **Milestone Pha 4**: admin trigger → xem → tự quyết áp dụng. Agent không bao giờ tự action.

## Xuyên suốt

| Ticket | Repo | Mô tả | Khi nào | Trạng thái |
|---|---|---|---|---|
| AG-90 | agent | CI pipeline (GitHub Actions: lint, test, eval mock-judge, build Docker) | Tuần 1 | ⬜ |
| AG-91 | agent | Deploy Modal (CPU, min_containers=0, staging + prod riêng) | Cuối Pha 1 | ⬜ |
| AG-92 | agent | README + runbook (GDPR data flow, cách thêm tool/golden case) | Liên tục | 🔄 (stub đã có) |

## Lịch đề xuất (spec mục 14)

```
Tuần 1   : AG-01 ✅ → AG-02 → AG-03   ·   BE-AG-01 → BE-AG-02   (song song được)  + AG-90
Tuần 2   : AG-10 → AG-11 → BE-AG-10 → BE-AG-04 → FE-AG-10
Tuần 3   : AG-12 (eval) → 🏁 Pha 1  + AG-91
Tuần 4   : AG-20 · AI-AG-20 · BE-AG-20
Tuần 5   : AG-21 → AG-22
Tuần 6   : AG-23 → BE-AG-21 + FE-AG-20 → 🏁 Pha 2
Tuần 7-8 : BE-AG-30 → AG-30 → FE-AG-30 → 🏁 Pha 3
Tuần 9   : AG-40 → BE-AG-40 + FE-AG-40 → 🏁 Pha 4
```
