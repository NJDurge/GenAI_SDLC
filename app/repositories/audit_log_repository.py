"""
audit_log_repository.py
-----------------------
All database operations for AuditLog records.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.base import BaseRepository
from app.models.audit_log import AuditLog


class AuditLogRepository(BaseRepository[AuditLog]):

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, AuditLog)

    async def create_log(
        self,
        event_type: str,
        workflow_id: str | None = None,
        description: str | None = None,
        metadata: dict | None = None,
    ) -> AuditLog:
        """Append a new audit log entry."""
        log = AuditLog(
            event_type=event_type,
            workflow_id=workflow_id,
            description=description,
            extra_data=metadata or {},
        )
        return await self.save(log)

    async def get_by_workflow(self, workflow_id: str) -> list[AuditLog]:
        """Return all audit log entries for a workflow, chronologically."""
        result = await self.session.execute(
            select(AuditLog)
            .where(AuditLog.workflow_id == workflow_id)
            .order_by(AuditLog.created_at)
        )
        return list(result.scalars().all())
