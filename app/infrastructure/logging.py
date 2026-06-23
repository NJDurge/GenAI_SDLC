"""
logging.py
----------
Structured JSON logging using structlog.

Every log line is a JSON object containing:
  - timestamp   (ISO 8601)
  - log level
  - logger name
  - all context fields you pass (request_id, workflow_id, etc.)

In development, logs are printed in a nice human-readable format.
In production, logs are printed as JSON (for log aggregators like ELK).
"""

import logging
import sys

import structlog

from app.config.settings import settings


def setup_logging() -> None:
    """
    Configure structlog. Call this once at application startup,
    before any logger is used.
    """
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    # Configure the standard Python logging to forward to structlog
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
    )

    # Processors transform each log entry before it is emitted.
    # They run in order, each receiving the output of the previous one.
    shared_processors = [
        structlog.contextvars.merge_contextvars,        # Merge bound context
        structlog.stdlib.add_log_level,                 # Add "level" field
        structlog.stdlib.add_logger_name,               # Add "logger" field
        structlog.processors.TimeStamper(fmt="iso"),    # Add "timestamp"
        structlog.processors.StackInfoRenderer(),       # Add stack traces
        structlog.processors.format_exc_info,           # Format exceptions
    ]

    # In production use JSON; in development use coloured text
    if settings.is_production:
        shared_processors.append(structlog.processors.JSONRenderer())
    else:
        shared_processors.append(structlog.dev.ConsoleRenderer())

    structlog.configure(
        processors=shared_processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
