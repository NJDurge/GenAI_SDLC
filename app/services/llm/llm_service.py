"""
llm_service.py
--------------
Centralized LLM gateway. Agents MUST NOT call DIALProvider directly.

Architecture:
  Agent
    ↓
  LLMService          ← this file
    ↓
  Redis Cache         — identical prompts return instantly (zero API cost)
    ↓ (cache miss)
  tenacity retry      — exponential backoff on transient LLM failures
    ↓
  DIALProvider        — EPAM DIAL API call
    ↓
  Cache result in Redis for future calls

Implements BaseLLMProvider so agents see zero difference between
LLMService and DIALProvider — full provider abstraction.

Adding a new LLM provider (OpenAI, Ollama, Azure):
  1. Create a class extending BaseLLMProvider
  2. Pass it to LLMService(provider=new_provider)
  3. Zero agent code changes needed
"""

import hashlib
from typing import Any

from tenacity import AsyncRetrying, stop_after_attempt, wait_exponential

from app.services.llm.base import BaseLLMProvider
from app.services.cache_service import CacheService
from app.infrastructure.redis import get_redis_client
from app.config.settings import settings
import structlog

logger = structlog.get_logger(__name__)


class LLMService(BaseLLMProvider):
    """
    Centralized LLM gateway with Redis caching, tenacity retries, and logging.

    Wraps any BaseLLMProvider (e.g. DIALProvider) so agents always talk
    to LLMService — never to the raw provider directly.
    """

    def __init__(self, provider: BaseLLMProvider) -> None:
        self._provider = provider

    # ── Private helpers ───────────────────────────────────────────────
    async def _get_cache(self) -> CacheService:
        """Lazily get CacheService. Redis is guaranteed ready after app startup."""
        redis = await get_redis_client()
        return CacheService(redis_client=redis)

    @staticmethod
    def _build_cache_key(
        prompt: str,
        system_prompt: str,
        temperature: float,
        suffix: str = "",
    ) -> str:
        """
        SHA-256 of all inputs that affect the LLM response.
        Different schema names or temperatures produce different cache keys.
        """
        raw = f"{prompt}::{system_prompt}::{temperature}::{suffix}"
        return hashlib.sha256(raw.encode()).hexdigest()

    # ── Public interface (BaseLLMProvider) ────────────────────────────
    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> str:
        """
        Generate plain-text response with caching and retries.

        Flow: cache check → (miss) retry → DIALProvider → cache store → return
        """
        cache_key = self._build_cache_key(prompt, system_prompt, temperature)
        cache = await self._get_cache()

        cached = await cache.get_llm_response(cache_key)
        if cached:
            logger.info("llm_cache_hit", type="text", key=cache_key[:12])
            return cached

        result: str = ""
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(settings.dial_max_retries),
            wait=wait_exponential(multiplier=1, min=2, max=10),
            reraise=True,
        ):
            with attempt:
                logger.debug(
                    "llm_generate_attempt",
                    attempt_number=attempt.retry_state.attempt_number,
                    prompt_chars=len(prompt),
                )
                result = await self._provider.generate(
                    prompt=prompt,
                    system_prompt=system_prompt,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )

        await cache.set_llm_response(cache_key, result)
        logger.info(
            "llm_generate_ok",
            prompt_chars=len(prompt),
            response_chars=len(result),
        )
        return result

    async def generate_structured(
        self,
        prompt: str,
        output_schema: type,
        system_prompt: str = "",
        temperature: float = 0.3,
    ) -> Any:
        """
        Generate structured Pydantic output with caching and retries.

        Cached value is stored as JSON and deserialized back to the schema
        on cache hit — zero LLM cost for repeated identical prompts.
        """
        cache_key = self._build_cache_key(
            prompt, system_prompt, temperature, output_schema.__name__
        )
        cache = await self._get_cache()

        cached_raw = await cache.get_llm_response(cache_key)
        if cached_raw:
            logger.info(
                "llm_cache_hit",
                type="structured",
                schema=output_schema.__name__,
                key=cache_key[:12],
            )
            return output_schema.model_validate_json(cached_raw)

        result: Any = None
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(settings.dial_max_retries),
            wait=wait_exponential(multiplier=1, min=2, max=10),
            reraise=True,
        ):
            with attempt:
                logger.debug(
                    "llm_structured_attempt",
                    schema=output_schema.__name__,
                    attempt_number=attempt.retry_state.attempt_number,
                )
                result = await self._provider.generate_structured(
                    prompt=prompt,
                    output_schema=output_schema,
                    system_prompt=system_prompt,
                    temperature=temperature,
                )

        await cache.set_llm_response(cache_key, result.model_dump_json())
        logger.info(
            "llm_structured_ok",
            schema=output_schema.__name__,
            prompt_chars=len(prompt),
        )
        return result
