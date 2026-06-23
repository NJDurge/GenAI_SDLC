"""
base.py  (agents)
-----------------
Abstract base class that every SDLC agent extends.

What the base class handles for you:
  - Structured logging with workflow/agent context
  - Execution timing
  - Wrapping unexpected errors into AgentExecutionException

Every concrete agent only needs to implement run().
"""

import time
from abc import ABC, abstractmethod

from app.services.llm.base import BaseLLMProvider
from app.core.exceptions import AgentExecutionException
import structlog


class BaseAgent(ABC):
    """Abstract base for all SDLC agents."""

    # Subclasses override this with their specific name constant
    name: str = "base_agent"

    def __init__(self, llm_provider: BaseLLMProvider) -> None:
        # Dependency-inject the LLM provider so tests can mock it
        self.llm = llm_provider
        self.logger = structlog.get_logger(self.__class__.__name__)

    # ── Must be implemented by every agent ─────────────────────
    @abstractmethod
    async def run(self, state: dict) -> dict:
        """
        Core agent logic.

        Reads from state, calls the LLM, writes output back to state.

        Args:
            state: Shared LangGraph workflow state dict
        Returns:
            Updated state dict with this agent's output added
        """
        ...

    # ── Called by LangGraph nodes ──────────────────────────────
    async def execute(self, state: dict) -> dict:
        """
        Wrapper around run() that adds logging, timing, and error handling.
        LangGraph nodes call this instead of run() directly.
        """
        workflow_id = state.get("workflow_id", "unknown")

        # Bind context so every log from this agent includes these fields
        self.logger = self.logger.bind(
            agent_name=self.name,
            workflow_id=workflow_id,
        )

        self.logger.info("agent_started")
        start = time.time()

        try:
            updated_state = await self.run(state)
            duration = round(time.time() - start, 2)
            self.logger.info("agent_completed", duration_seconds=duration)
            return updated_state

        except AgentExecutionException:
            raise  # Already formatted — pass through unchanged

        except Exception as exc:
            duration = round(time.time() - start, 2)
            self.logger.error("agent_failed", error=str(exc), duration_seconds=duration)
            raise AgentExecutionException(agent_name=self.name, message=str(exc))
