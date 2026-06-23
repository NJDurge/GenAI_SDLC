"""
workflow_repository.py
----------------------
All database operations for Workflow records.
"""

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.repositories.base import BaseRepository
from app.models.workflow import Workflow
from app.core.constants import WorkflowStatus


class WorkflowRepository(BaseRepository[Workflow]):

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Workflow)

    async def create(self, user_requirement: str) -> Workflow:
        """Insert a new workflow with PENDING status."""
        workflow = Workflow(
            user_requirement=user_requirement,
            status=WorkflowStatus.PENDING,
        )
        return await self.save(workflow)

    async def get_with_executions(self, workflow_id: str) -> Workflow | None:
        """
        Fetch a workflow including all its agent executions in one query.
        selectinload avoids the N+1 query problem.
        """
        result = await self.session.execute(
            select(Workflow)
            .where(Workflow.id == workflow_id)
            .options(selectinload(Workflow.agent_executions))
        )
        return result.scalar_one_or_none()

    async def update_status(
        self,
        workflow_id: str,
        status: str,
        error_message: str | None = None,
    ) -> None:
        """Update the workflow status and optionally record an error."""
        values: dict = {"status": status, "updated_at": datetime.utcnow()}

        if status == WorkflowStatus.COMPLETED:
            values["completed_at"] = datetime.utcnow()

        if error_message:
            values["error_message"] = error_message

        await self.session.execute(
            update(Workflow).where(Workflow.id == workflow_id).values(**values)
        )

    async def get_recent(self, limit: int = 10) -> list[Workflow]:
        """Return the most recently created workflows."""
        result = await self.session.execute(
            select(Workflow).order_by(Workflow.created_at.desc()).limit(limit)
        )
        return list(result.scalars().all())
