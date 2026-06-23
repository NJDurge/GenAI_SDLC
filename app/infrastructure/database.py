"""
database.py
-----------
SQLAlchemy async database setup.

Key concepts:
  - engine   : manages the PostgreSQL connection pool
  - session  : unit-of-work; one session per request
  - Base     : all ORM models inherit from this

Usage in routes (via dependency injection):
    async def my_route(db: AsyncSession = Depends(get_db_session)):
        ...
"""

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
)
from sqlalchemy.orm import DeclarativeBase

from app.config.settings import settings
import structlog

logger = structlog.get_logger(__name__)


# ── ORM Base class ───────────────────────────────────────────
# Every SQLAlchemy model file must inherit from this Base.
class Base(DeclarativeBase):
    pass


# ── Async engine ─────────────────────────────────────────────
# The engine manages the PostgreSQL connection pool.
# pool_pre_ping=True  →  tests connections before using them
engine = create_async_engine(
    settings.database_url,
    pool_size=settings.database_pool_size,
    max_overflow=settings.database_max_overflow,
    echo=settings.database_echo,   # Set True to print SQL in logs
    pool_pre_ping=True,
)


# ── Session factory ──────────────────────────────────────────
# Call this to open a new database session.
# expire_on_commit=False  →  objects stay usable after commit
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


# ── FastAPI dependency ───────────────────────────────────────
async def get_db_session():
    """
    Yields a database session for use in one API request.

    - Commits on success
    - Rolls back on any exception
    - Always closes the session at the end
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# ── Startup / shutdown helpers ───────────────────────────────
async def init_database() -> None:
    """Create all tables that don't exist yet. Called on app startup."""
    async with engine.begin() as conn:
        # In production, use Alembic migrations instead.
        # This is fine for local dev / first run.
        await conn.run_sync(Base.metadata.create_all)
    logger.info("database_initialized")


async def close_database() -> None:
    """Dispose the connection pool. Called on app shutdown."""
    await engine.dispose()
    logger.info("database_connection_closed")
