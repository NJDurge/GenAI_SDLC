"""
health.py  (routes)
-------------------
Health check endpoint.

Used by:
  - Docker health checks
  - Load balancers
  - Monitoring tools (Prometheus, etc.)
"""

from datetime import datetime

from fastapi import APIRouter

from app.schemas.common import HealthResponse
from app.config.settings import settings

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health Check",
    description="Returns 200 OK when the service is healthy.",
)
async def health_check() -> HealthResponse:
    """Simple liveness probe — no external dependencies checked."""
    return HealthResponse(
        status="healthy",
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.utcnow(),
    )
