"""
main.py
-------
FastAPI application entry point.

Everything that happens at startup/shutdown lives here:
  - Logging setup
  - Database connection
  - Redis connection
  - LangSmith tracing
  - Middleware registration
  - Exception handler registration
  - Route registration

To run locally:
    uvicorn app.main:app --reload
"""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config.settings import settings
from app.infrastructure.logging import setup_logging
from app.infrastructure.database import init_database, close_database
from app.infrastructure.redis import init_redis, close_redis
from app.api.router import api_router
from app.core.middleware import RequestLoggingMiddleware
from app.core.security import limiter, get_cors_config
from app.core.exceptions import AppBaseException
import structlog

# ── Setup logging FIRST, before any logger is used ────────────────
setup_logging()
logger = structlog.get_logger(__name__)


# ── Lifespan: startup + shutdown logic ────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Code before `yield` runs on startup.
    Code after  `yield` runs on shutdown.
    FastAPI guarantees shutdown code runs even if the app crashes.
    """
    # ── STARTUP ────────────────────────────────────────────
    logger.info(
        "application_starting",
        version=settings.app_version,
        env=settings.app_env,
    )

    await init_database()   # Connect to PostgreSQL, create tables
    await init_redis()      # Connect to Redis

    # Enable LangSmith tracing if an API key was provided
    if settings.langchain_api_key:
        os.environ["LANGCHAIN_API_KEY"]      = settings.langchain_api_key
        os.environ["LANGCHAIN_TRACING_V2"]   = str(settings.langchain_tracing_v2).lower()
        os.environ["LANGCHAIN_PROJECT"]      = settings.langchain_project
        logger.info("langsmith_enabled", project=settings.langchain_project)

    logger.info("application_ready")

    yield   # ← Application serves requests here

    # ── SHUTDOWN ───────────────────────────────────────────
    logger.info("application_shutting_down")
    await close_database()
    await close_redis()
    logger.info("application_stopped")


# ── Create the FastAPI app ─────────────────────────────────────────
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "AI-powered Multi-Agent SDLC Platform. "
        "Automates Requirement Analysis, Design, Coding, Testing, "
        "Review, and Documentation using LangGraph agents."
    ),
    docs_url="/docs",    # Swagger UI at /docs
    redoc_url="/redoc",  # ReDoc UI at /redoc
    lifespan=lifespan,
)


# ── Rate limiting ──────────────────────────────────────────────────
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


# ── Middleware (runs on every request) ─────────────────────────────
# Order matters: first registered = outermost wrapper
app.add_middleware(CORSMiddleware, **get_cors_config())
app.add_middleware(RequestLoggingMiddleware)


# ── Exception handlers ─────────────────────────────────────────────
@app.exception_handler(AppBaseException)
async def app_exception_handler(request: Request, exc: AppBaseException) -> JSONResponse:
    """
    Convert any custom AppBaseException into a structured JSON error response.
    This prevents internal implementation details from leaking to clients.
    """
    logger.warning(
        "handled_exception",
        error_type=type(exc).__name__,
        message=exc.message,
        request_id=getattr(request.state, "request_id", "unknown"),
    )
    return JSONResponse(
        status_code=400,
        content={
            "error":   type(exc).__name__,
            "message": exc.message,
            "details": exc.details,
        },
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Catch-all: prevents stack traces from leaking to API clients.
    All unexpected errors are logged with full details server-side.
    """
    logger.error(
        "unhandled_exception",
        error_type=type(exc).__name__,
        error=str(exc),
        request_id=getattr(request.state, "request_id", "unknown"),
    )
    return JSONResponse(
        status_code=500,
        content={
            "error":   "InternalServerError",
            "message": "An unexpected error occurred. Please try again.",
        },
    )


# ── Register all API routes ────────────────────────────────────────
app.include_router(api_router)
