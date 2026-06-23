"""
agent_execution_repository.py
------------------------------
All database operations for AgentExecution records.
"""

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.base import BaseRepository
from app.models.agent_execution import AgentExecution
from app.core.constants import AgentStatus


class AgentExecutionRepository(BaseRepository[AgentExecution]):

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, AgentExecution)

    async def create(self, workflow_id: str, agent_name: str) -> AgentExecution:
        """Create a placeholder execution record (PENDING) before the agent runs."""
        execution = AgentExecution(
            workflow_id=workflow_id,
            agent_name=agent_name,
            status=AgentStatus.PENDING,
        )
        return await self.save(execution)

    async def mark_running(self, execution_id: str) -> None:
        """Mark an execution as RUNNING when the agent starts."""
        await self.session.execute(
            update(AgentExecution)
            .where(AgentExecution.id == execution_id)
            .values(status=AgentStatus.RUNNING)
        )

    async def complete(
        self,
        execution_id: str,
        output_data: dict,
        execution_time_seconds: float,
        tokens_used: int | None = None,
    ) -> None:
        """Save the agent's output and mark as COMPLETED."""
        await self.session.execute(
            update(AgentExecution)
            .where(AgentExecution.id == execution_id)
            .values(
                status=AgentStatus.COMPLETED,
                output_data=output_data,
                execution_time_seconds=execution_time_seconds,
                tokens_used=tokens_used,
                completed_at=datetime.utcnow(),
            )
        )

    async def fail(self, execution_id: str, error_message: str) -> None:
        """Record the error and mark as FAILED."""
        await self.session.execute(
            update(AgentExecution)
            .where(AgentExecution.id == execution_id)
            .values(
                status=AgentStatus.FAILED,
                error_message=error_message,
                completed_at=datetime.utcnow(),
            )
        )

    async def get_by_workflow(self, workflow_id: str) -> list[AgentExecution]:
        """Return all agent executions for a workflow, oldest first."""
        result = await self.session.execute(
            select(AgentExecution)
            .where(AgentExecution.workflow_id == workflow_id)
            .order_by(AgentExecution.created_at)
        )
        return list(result.scalars().all())
