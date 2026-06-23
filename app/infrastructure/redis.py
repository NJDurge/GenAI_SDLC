"""
redis.py
--------
Redis connection setup.

The client is created once on startup and reused for every request.
This avoids the overhead of opening a new TCP connection each time.
"""

import redis.asyncio as aioredis
from redis.asyncio import Redis

from app.config.settings import settings
import structlog

logger = structlog.get_logger(__name__)

# Module-level client — None until init_redis() is called
_redis_client: Redis | None = None


async def get_redis_client() -> Redis:
    """Returns the shared Redis client instance."""
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,  # Return str instead of bytes
        )
    return _redis_client


async def init_redis() -> None:
    """Connect to Redis and verify the connection. Called on app startup."""
    client = await get_redis_client()
    await client.ping()  # Raises if Redis is unreachable
    logger.info("redis_connected", url=settings.redis_url)


async def close_redis() -> None:
    """Close the Redis connection. Called on app shutdown."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None
    logger.info("redis_connection_closed")
