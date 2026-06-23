"""
base.py  (repositories)
------------------------
Generic repository with common CRUD operations.

The Repository Pattern keeps database access in one place.
Routes and services never write raw SQL — they call repository methods.

Generic[T] means T is replaced with the actual ORM model class
when a subclass is created, e.g. BaseRepository[Workflow].
"""

from typing import Generic, TypeVar, Type
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

T = TypeVar("T")


class BaseRepository(Generic[T]):
    """Provides get / list / count / save / delete for any ORM model."""

    def __init__(self, session: AsyncSession, model: Type[T]) -> None:
        self.session = session
        self.model = model

    async def get_by_id(self, record_id: str) -> T | None:
        """Fetch one record by primary key. Returns None if not found."""
        result = await self.session.execute(
            select(self.model).where(self.model.id == record_id)
        )
        return result.scalar_one_or_none()

    async def get_all(self, limit: int = 100, offset: int = 0) -> list[T]:
        """Fetch all records with pagination."""
        result = await self.session.execute(
            select(self.model).limit(limit).offset(offset)
        )
        return list(result.scalars().all())

    async def count(self) -> int:
        """Return total row count."""
        result = await self.session.execute(
            select(func.count()).select_from(self.model)
        )
        return result.scalar_one()

    async def save(self, record: T) -> T:
        """Insert or update a record and return the refreshed instance."""
        self.session.add(record)
        await self.session.flush()    # Flush to get auto-generated ID
        await self.session.refresh(record)
        return record

    async def delete(self, record: T) -> None:
        """Delete a record from the database."""
        await self.session.delete(record)
        await self.session.flush()
