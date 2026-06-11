"""GET /health — liveness probe, no auth (AG-01)."""

from fastapi import APIRouter

from app.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "env": get_settings().app_env}
