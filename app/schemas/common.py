"""
common.py (schemas)
-------------------
Shared Pydantic models used across multiple routes.
"""

from datetime import datetime
from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Returned by GET /api/v1/health"""
    status: str
    version: str
    environment: str
    timestamp: datetime


class ErrorResponse(BaseModel):
    """Standard error shape returned by exception handlers."""
    error: str
    message: str
    details: dict = {}
    request_id: str | None = None
