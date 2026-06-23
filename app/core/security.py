"""
security.py
-----------
CORS and rate-limiting configuration.

JWT authentication is intentionally excluded from MVP scope
and will be added in a future phase.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config.settings import settings

# Rate limiter using the client's IP address as the key.
# Usage on a route:  @limiter.limit("60/minute")
limiter = Limiter(key_func=get_remote_address)


def get_cors_config() -> dict:
    """
    Returns keyword arguments for FastAPI's CORSMiddleware.

    In production, replace ["*"] with specific allowed origins.
    """
    return {
        "allow_origins": settings.cors_origins,
        "allow_credentials": True,
        "allow_methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["*"],
    }
