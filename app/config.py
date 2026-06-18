"""Application settings loaded from environment variables (spec section 10).

All fields default to safe development values so the app can boot without a
.env file — endpoints that need a secret validate it at call time instead.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # ── App ──
    app_env: str = "development"
    debug: bool = True

    # ── LLM (project decision 2026-06-11: Mistral, not Anthropic — see CLAUDE.md) ──
    llm_provider: str = "mistral"
    mistral_api_key: str = ""
    llm_model: str = "mistral-medium-latest"  # GĐ1 default: ≈ Gemini Flash price, run `make eval` before changing

    # ── Internal services ──
    backend_internal_url: str = "http://localhost:8000/v1/internal/agent"
    agent_service_token: str = ""
    ai_service_url: str = ""
    ai_service_token: str = ""

    # ── RAG (Pha 2) ──
    pinecone_api_key: str = ""

    # ── Observability (Langfuse) ──
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    # ── Agent limits (spec section 9.5) ──
    max_tool_calls_per_turn: int = 8
    max_llm_iterations: int = 15
    agent_request_timeout_s: int = 120


@lru_cache
def get_settings() -> Settings:
    return Settings()
