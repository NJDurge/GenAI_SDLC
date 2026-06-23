"""
dial_provider.py
----------------
EPAM DIAL LLM provider implementation.

EPAM DIAL exposes an OpenAI-compatible REST API, so we use
LangChain's ChatOpenAI client pointed at the DIAL endpoint.

Features:
  - Plain text generation
  - Structured output (Pydantic model parsing via function calling)
  - Timeout and retry handling
  - Structured logging
"""

import httpx
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from app.services.llm.base import BaseLLMProvider
from app.config.settings import settings
from app.core.exceptions import LLMProviderException, LLMTimeoutException
import structlog

logger = structlog.get_logger(__name__)


class DIALProvider(BaseLLMProvider):
    """
    LLM provider for EPAM DIAL.

    EPAM DIAL follows the Azure OpenAI API format:
      POST {endpoint}/openai/deployments/{deployment}/chat/completions?api-version=...

    So we use AzureChatOpenAI which builds that URL automatically.
    """

    def __init__(self) -> None:
        self._model_name  = settings.dial_model_name
        self._api_key     = settings.dial_api_key
        self._api_version = settings.dial_api_version
        self._timeout     = settings.dial_timeout
        self._max_retries = settings.dial_max_retries

        # AzureChatOpenAI expects the base host (no /openai suffix).
        # e.g. https://ai-proxy.lab.epam.com  (not .../openai)
        raw = settings.dial_api_base.rstrip("/")
        self._azure_endpoint = raw[:-7] if raw.endswith("/openai") else raw

    # ── Private helpers ──────────────────────────────────────
    def _build_llm(self, temperature: float, max_tokens: int = 4096) -> AzureChatOpenAI:
        """
        Create an AzureChatOpenAI instance configured for DIAL.

        AzureChatOpenAI builds the URL as:
          {azure_endpoint}/openai/deployments/{azure_deployment}/chat/completions
        which matches the EPAM DIAL routing.
        """
        return AzureChatOpenAI(
            azure_endpoint=self._azure_endpoint,
            azure_deployment=self._model_name,
            openai_api_key=self._api_key,
            openai_api_version=self._api_version,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=self._timeout,
            max_retries=self._max_retries,
        )

    # ── Public interface ──────────────────────────────────────
    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> str:
        """Call DIAL and return a plain-text response."""
        llm = self._build_llm(temperature=temperature, max_tokens=max_tokens)

        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))

        try:
            logger.debug("llm_call_started", model=self._model_name)
            response = await llm.ainvoke(messages)
            logger.debug("llm_call_completed", usage=response.usage_metadata)
            return response.content
        except httpx.TimeoutException as exc:
            raise LLMTimeoutException(f"DIAL request timed out: {exc}")
        except Exception as exc:
            logger.error("llm_call_failed", error=str(exc))
            raise LLMProviderException(f"DIAL request failed: {exc}")

    async def generate_structured(
        self,
        prompt: str,
        output_schema: type,
        system_prompt: str = "",
        temperature: float = 0.3,
    ) -> object:
        """
        Call DIAL and parse the response into a Pydantic object.

        LangChain's with_structured_output() uses function calling
        under the hood so the LLM is forced to return valid JSON
        matching the schema.
        """
        llm = self._build_llm(temperature=temperature)

        # method="function_calling" avoids the strict JSON schema mode that
        # rejects list[dict] fields (introduced as default in langchain-openai>=0.3)
        structured_llm = llm.with_structured_output(output_schema, method="function_calling")

        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        messages.append(HumanMessage(content=prompt))

        try:
            logger.debug("llm_structured_call_started", schema=output_schema.__name__)
            result = await structured_llm.ainvoke(messages)
            logger.debug("llm_structured_call_completed")
            return result
        except httpx.TimeoutException as exc:
            raise LLMTimeoutException(f"DIAL structured request timed out: {exc}")
        except Exception as exc:
            logger.error("llm_structured_call_failed", error=str(exc))
            raise LLMProviderException(f"DIAL structured request failed: {exc}")
