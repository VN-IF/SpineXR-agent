# SpineXR Agent Service

LLM orchestration service for the SpineXR clinical decision support system.

**Currently building Phase 1 (Trial)** — a lean agent for doctors trialling the
tool, deployed in the EU. A single 3-node graph
(`orchestrator → synthesizer → verifier`, built on **LangGraph**) does two
things over the YOLO inference JSON: **chat** (explain detections) and **draft
report** generation. It answers in the doctor's language — **Vietnamese, English
or French** (request field `language`). It is stateless, never receives images,
and stores nothing.

> ⚠️ All agent output is advisory only and ends with a mandatory disclaimer —
> the physician retains full diagnostic responsibility. Phase 1 stores no
> patient data: the agent receives only the result JSON + chat history + the new
> message (no images).

Phase 2 (full multi-agent, tools, Pinecone/RAG, persistent sessions) is out of
scope for now — see `spec-phase-2.md`.

## Architecture (Phase 1)

```
SpineXR-frontend (Next.js, doctor in VN)
       │  client-side de-identification → upload (JPEG/PNG only)
SpineXR-backend (FastAPI, VPS)         ←── ephemeral /v1/trial/* flow, stores nothing
       │  ├──► SpineXR-ai     (Modal GPU)   : YOLO → result JSON (image discarded)
       │  └──► SpineXR-agent  (same VPS)    : chat + report  ←── this repo, internal-only
```

The frontend never calls this service directly. The backend dispatches requests
(auth: `AGENT_SERVICE_TOKEN`) and proxies the SSE stream back.

- Operative spec: **spec-phase-1.md** · Progress: [TICKETS.md](TICKETS.md) · Working notes: [CLAUDE.md](CLAUDE.md)
- LLM provider: **Mistral** (`mistral-medium-latest` by default) via the provider
  abstraction in [core/llm_client.py](app/core/llm_client.py) — kept after a pricing
  check (medium ≈ Gemini Flash price + Mistral is an EU company). Framework: **LangGraph**.

## Setup

```bash
git clone <repo-url> && cd SpineXR-agent
make setup                 # venv + dependencies (WSL: uses python3)
cp .env.example .env       # fill in MISTRAL_API_KEY etc.
make dev                   # http://localhost:8001 (backend owns :8000)
curl http://localhost:8001/health   # → {"status":"ok","env":"development"}
```

Dev environment is **WSL Ubuntu** (Linux venv at `.venv/bin`); run `make` from WSL.

## Development

```bash
make lint       # ruff check + format check (CI gate)
make format     # auto-fix
make test       # pytest — LLM-marked tests skipped
make test-llm   # real-LLM integration tests (needs MISTRAL_API_KEY)
make eval       # eval suite (arrives with ticket AG-P1-04)
make deploy     # deploy runs via GitHub Actions (push main → staging, tag v* → production)
```

> ⚠️ LLM tier: free tier only for dev/test with **fake data**; real trials with
> patient images/results require the **paid** tier (no training on your data —
> spec-phase-1 section 5.3).

README runbook + GDPR "Data Flow & Privacy" section will be expanded in P1-DOCS.
