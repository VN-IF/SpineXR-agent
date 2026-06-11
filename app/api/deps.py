"""Auth dependencies for backend → agent calls (spec section 5.2).

Every agent endpoint (copilot, reasoning, chat, workflow) must depend on
``verify_service_token``. Only /health is public.
"""

import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings, get_settings

_bearer = HTTPBearer(auto_error=False)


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
