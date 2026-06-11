# SpineXR Agent Service

LLM orchestration service for the SpineXR clinical decision support system.
Provides four agent modes over the existing YOLO inference results: **copilot**
(explain results in Vietnamese), **reasoning** (analysis with similar cases +
medical guidelines RAG), **clinical** (case-scoped multi-turn chat), and
**workflow** (suggestion-only triage hints).

> ⚠️ All agent output is advisory only and ends with a mandatory disclaimer —
> the physician retains full diagnostic responsibility.

## Architecture

```
SpineXR-frontend (Next.js)
       │  REST + SSE
SpineXR-backend (FastAPI + PostgreSQL)        ←── sole orchestrator
       │  ├──► SpineXR-ai     (Modal GPU)  : YOLO + embeddings + Pinecone
       │  └──► SpineXR-agent  (Modal CPU)  : LLM orchestration  ←── this repo
       │              └──► calls backend internal API for data
```

The frontend never calls this service directly. The backend dispatches
requests (auth: `AGENT_SERVICE_TOKEN`) and proxies SSE streams back.

- Full spec: [spec-agent.md](spec-agent.md) · Progress: [TICKETS.md](TICKETS.md) · Working notes: [CLAUDE.md](CLAUDE.md)
- LLM provider: **Mistral** (`mistral-large-latest` by default) via the official `mistralai` SDK — no LangChain.

## Setup

```bash
git clone <repo-url> && cd SpineXR-agent
make setup                 # venv + dependencies
cp .env.example .env       # fill in MISTRAL_API_KEY etc.
make dev                   # http://localhost:8001 (backend owns :8000)
curl http://localhost:8001/health   # → {"status":"ok","env":"development"}
```

On Windows run `make` from Git Bash (same convention as `spinexr-backend`).

## Development

```bash
make lint       # ruff check + format check (CI gate)
make format     # auto-fix
make test       # pytest — LLM-marked tests skipped
make test-llm   # real-LLM integration tests (needs MISTRAL_API_KEY)
make eval       # eval suite (arrives with ticket AG-12)
make deploy     # Modal deploy (arrives with ticket AG-91)
```

Full runbook, GDPR data-flow documentation, and troubleshooting will be added
in ticket AG-92.
