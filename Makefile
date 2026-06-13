# SpineXR Agent Service
# On Windows, run via Git Bash (same convention as spinexr-backend).
.PHONY: setup dev lint format test test-llm eval deploy

ifeq ($(OS),Windows_NT)
VENV_BIN := .venv/Scripts
BOOTSTRAP_PY := python        # Windows: the launcher is `python`
else
VENV_BIN := .venv/bin
BOOTSTRAP_PY := python3       # Linux/WSL/macOS: Ubuntu ships only `python3`
endif
PY := $(VENV_BIN)/python

setup:               ## Create venv + install dependencies
	$(BOOTSTRAP_PY) -m venv .venv
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -r requirements.txt

dev:                 ## Run the API with hot reload on :8001 (backend owns :8000)
	$(PY) -m uvicorn app.main:app --reload --port 8001

lint:                ## ruff check + format check (CI blocking gate)
	$(PY) -m ruff check app tests
	$(PY) -m ruff format --check app tests

format:              ## Auto-format + fix imports
	$(PY) -m ruff format app tests
	$(PY) -m ruff check --fix app tests

test:                ## Run tests (LLM-marked tests are skipped by default)
	$(PY) -m pytest -v

test-llm:            ## Integration tests against the real LLM (needs MISTRAL_API_KEY)
	RUN_LLM_TESTS=1 $(PY) -m pytest -v -m llm

eval:                ## Eval suite (spec section 8) — implemented in ticket AG-12
	@echo "make eval: eval harness not implemented yet — arrives with ticket AG-12 (Pha 1)."

deploy:              ## Modal deploy — implemented in ticket AG-91
	@echo "make deploy: Modal deployment not implemented yet — arrives with ticket AG-91."
