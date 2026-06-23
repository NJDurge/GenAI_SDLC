"""
cache_service.py
----------------
Redis caching for LLM responses and workflow state.

Why cache LLM responses?
  - LLM calls cost money (tokens)
  - LLM calls are slow (10–30 seconds)
  - Identical prompts return the same result — cache it!

Cache key format:  "llm:response:{md5_of_prompt}"
"""

import json
import hashlib

from redis.asyncio import Redis

from app.infrastructure.redis import get_redis_client
from app.config.settings import settings
from app.core.constants import CacheKey
import structlog

logger = structlog.get_logger(__name__)


class CacheService:
    """High-level interface for Redis caching operations."""

    def __init__(self, redis_client: Redis) -> None:
        self.redis = redis_client
        self.default_ttl = settings.redis_cache_ttl

    # ── Private helpers ──────────────────────────────────────
    @staticmethod
    def _make_key(prefix: str, identifier: str) -> str:
        """Hash the identifier so keys are always a fixed, short length."""
        hashed = hashlib.md5(identifier.encode()).hexdigest()
        return f"{prefix}:{hashed}"

    # ── LLM response cache ──────────────────────────────────
    async def get_llm_response(self, prompt: str) -> str | None:
        """Return cached LLM response, or None on cache miss."""
        key = self._make_key(CacheKey.LLM_RESPONSE, prompt)
        try:
            cached = await self.redis.get(key)
            if cached:
                logger.debug("cache_hit", prefix=CacheKey.LLM_RESPONSE)
                return cached
            return None
        except Exception as exc:
            # Cache failures must never break the app — just log and continue
            logger.warning("cache_get_error", error=str(exc))
            return None

    async def set_llm_response(
        self, prompt: str, response: str, ttl: int | None = None
    ) -> None:
        """Cache an LLM response."""
        key = self._make_key(CacheKey.LLM_RESPONSE, prompt)
        try:
            await self.redis.setex(key, ttl or self.default_ttl, response)
            logger.debug("cache_set", prefix=CacheKey.LLM_RESPONSE)
        except Exception as exc:
            logger.warning("cache_set_error", error=str(exc))

    # ── Workflow state cache ─────────────────────────────────
    async def set_workflow_state(
        self, workflow_id: str, state: dict, ttl: int = 3600
    ) -> None:
        """Temporarily store workflow state (used for long-running tasks)."""
        key = self._make_key(CacheKey.WORKFLOW, workflow_id)
        try:
            await self.redis.setex(key, ttl, json.dumps(state))
        except Exception as exc:
            logger.warning("workflow_state_cache_error", error=str(exc))

    async def get_workflow_state(self, workflow_id: str) -> dict | None:
        """Retrieve cached workflow state."""
        key = self._make_key(CacheKey.WORKFLOW, workflow_id)
        try:
            data = await self.redis.get(key)
            return json.loads(data) if data else None
        except Exception as exc:
            logger.warning("workflow_state_get_error", error=str(exc))
            return None

    async def delete(self, prefix: str, identifier: str) -> None:
        """Remove a cache entry."""
        key = self._make_key(prefix, identifier)
        try:
            await self.redis.delete(key)
        except Exception as exc:
            logger.warning("cache_delete_error", error=str(exc))
