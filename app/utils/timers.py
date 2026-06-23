"""
timers.py
---------
Context manager for measuring execution time of async operations.

Usage:
    async with timer("llm_call"):
        response = await llm.generate(prompt)
    # Logs: operation_timed operation=llm_call duration_seconds=12.3
"""

import time
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def timer(operation_name: str) -> AsyncGenerator[None, None]:
    """Measure and log how long an async block of code takes."""
    start = time.time()
    try:
        yield
    finally:
        duration = round(time.time() - start, 3)
        logger.debug(
            "operation_timed",
            operation=operation_name,
            duration_seconds=duration,
        )
