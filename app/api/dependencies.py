"""
dependencies.py
---------------
FastAPI shared dependencies injected into route handlers.

Using dependency injection means:
  - Routes declare *what* they need, not *how* to build it
  - Easy to swap implementations (e.g. swap DB in tests)
  - Automatic resource cleanup (session commits/rolls back)

Usage in a route:
    async def my_route(service: WorkflowService = Depends(get_workflow_service)):
        ...
"""

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database import get_db_session
from app.infrastructure.redis import get_redis_client
from app.services.workflow_service import WorkflowService
from app.services.cache_service import CacheService


async def get_workflow_service(
    session: AsyncSession = Depends(get_db_session),
) -> WorkflowService:
    """Provides a WorkflowService with a fresh DB session per request."""
    return WorkflowService(session=session)


async def get_cache_service() -> CacheService:
    """Provides a CacheService backed by the shared Redis client."""
    redis_client = await get_redis_client()
    return CacheService(redis_client=redis_client)


def get_request_id(request: Request) -> str:
    """Extract the request ID that RequestLoggingMiddleware attached."""
    return getattr(request.state, "request_id", "unknown")
