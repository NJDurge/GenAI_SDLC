"""
middleware.py
-------------
Custom FastAPI middleware that runs on every HTTP request.

This middleware:
  1. Generates a unique request_id for tracing
  2. Logs the incoming request
  3. Logs the outgoing response with duration
  4. Adds X-Request-ID header to response
"""

import time
import uuid

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import structlog

logger = structlog.get_logger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Logs every HTTP request/response pair.

    Every log line will contain the request_id so you can
    correlate all logs belonging to one request.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        # 1. Generate a unique ID for this request
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        start_time = time.time()

        # 2. Log the incoming request
        logger.info(
            "request_started",
            request_id=request_id,
            method=request.method,
            url=str(request.url),
            client_ip=request.client.host if request.client else "unknown",
        )

        # 3. Process the request through the rest of the app
        response = await call_next(request)

        # 4. Log the response
        duration_ms = round((time.time() - start_time) * 1000, 2)
        logger.info(
            "request_completed",
            request_id=request_id,
            status_code=response.status_code,
            duration_ms=duration_ms,
        )

        # 5. Add the request ID to the response headers (helps debugging)
        response.headers["X-Request-ID"] = request_id
        return response
