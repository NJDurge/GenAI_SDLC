"""
base.py  (LLM service)
----------------------
Abstract interface that every LLM provider must implement.

This is the Adapter Pattern:
  - All agents talk to BaseLLMProvider
  - The actual provider (DIAL, OpenAI, Azure, etc.) is swapped
    via dependency injection without changing any agent code

To add a new provider:
  1. Create a new class that extends BaseLLMProvider
  2. Implement generate() and generate_structured()
  3. Pass it to agents via the constructor
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseLLMProvider(ABC):
    """Abstract LLM provider interface."""

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        temperature: float = 0.3,
        max_tokens: int = 4096,
    ) -> str:
        """
        Send a prompt and return a plain-text response.

        Args:
            prompt:        The user/human message
            system_prompt: System instruction for the LLM
            temperature:   0 = deterministic, 1 = very creative
            max_tokens:    Maximum tokens in the response
        Returns:
            Plain text string
        """
        ...

    @abstractmethod
    async def generate_structured(
        self,
        prompt: str,
        output_schema: type,
        system_prompt: str = "",
        temperature: float = 0.3,
    ) -> Any:
        """
        Send a prompt and parse the response into a Pydantic model.

        Uses LLM function-calling / structured output to guarantee
        the response matches the schema (no manual JSON parsing).

        Args:
            prompt:        The user/human message
            output_schema: A Pydantic BaseModel class
            system_prompt: System instruction
            temperature:   Creativity level
        Returns:
            An instance of output_schema
        """
        ...
