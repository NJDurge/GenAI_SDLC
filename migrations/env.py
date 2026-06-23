"""
migrations/env.py
-----------------
Alembic environment configuration for async SQLAlchemy.

How Alembic works:
  - It reads your ORM models via `target_metadata`
  - Compares them to the current DB schema
  - Generates migration scripts (in migrations/versions/)
  - Applies them with: alembic upgrade head

Generate a new migration:
    alembic revision --autogenerate -m "your description"

Apply all pending migrations:
    alembic upgrade head
"""

import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config
from alembic import context

# Import all models so Alembic can detect schema changes.
# If you add a new model, import it here.
from app.infrastructure.database import Base
from app.models import workflow, agent_execution, audit_log  # noqa: F401

from app.config.settings import settings

# ── Alembic config object ──────────────────────────────────────────
config = context.config

# Override the database URL with the value from our settings
# so credentials are never hardcoded in alembic.ini
config.set_main_option("sqlalchemy.url", settings.database_url)

# Setup Python logging as defined in alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# This tells Alembic what the "ideal" schema looks like
target_metadata = Base.metadata


# ── Offline mode ───────────────────────────────────────────────────
def run_migrations_offline() -> None:
    """
    Run migrations without a live database connection.
    Generates SQL scripts instead of applying them directly.
    Useful for reviewing changes before applying.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


# ── Online (async) mode ────────────────────────────────────────────
def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations using an async database connection."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,  # Don't pool connections during migrations
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


# ── Entry point ────────────────────────────────────────────────────
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
