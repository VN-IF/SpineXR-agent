"""Dependencies for the agent endpoints (spec-phase-1 §5.2 / §6.3).

Every agent endpoint (chat, report) must depend on ``verify_service_token``.
Only /health is public. ``get_llm_client`` is a seam tests override with a fake.
"""

import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings, get_settings
from app.core.llm_client import LLMClient, build_llm_client

_bearer = HTTPBearer(auto_error=False)


def get_llm_client(settings: Annotated[Settings, Depends(get_settings)]) -> LLMClient:
    """Build the configured LLM client. Overridden in tests with a fake (no network)."""
    return build_llm_client(settings)


async def verify_service_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    """Require ``Authorization: Bearer <AGENT_SERVICE_TOKEN>`` (shared secret with backend)."""
    if (
        not settings.agent_service_token
        or credentials is None
        or not secrets.compare_digest(credentials.credentials, settings.agent_service_token)
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid service token")
