"""
agent_execution.py (model)
--------------------------
Tracks a single agent's execution within a workflow.

For a workflow with 6 agents, there will be 6 AgentExecution rows,
one per agent, all linked to the same workflow_id.
"""

import uuid
from datetime import datetime

from sqlalchemy import String, Text, Float, Integer, DateTime, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.infrastructure.database import Base
from app.core.constants import AgentStatus


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    # Foreign key to the parent workflow
    workflow_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("workflows.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # e.g. "requirement_agent", "coding_agent"
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)

    status: Mapped[str] = mapped_column(
        SAEnum(
            AgentStatus.PENDING,
            AgentStatus.RUNNING,
            AgentStatus.COMPLETED,
            AgentStatus.FAILED,
            AgentStatus.SKIPPED,
            name="agent_status_enum",
        ),
        default=AgentStatus.PENDING,
        nullable=False,
    )

    # JSONB lets us store any dict without a fixed schema
    input_data:  Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    output_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    error_message:            Mapped[str | None]   = mapped_column(Text,    nullable=True)
    execution_time_seconds:   Mapped[float | None]  = mapped_column(Float,   nullable=True)
    tokens_used:              Mapped[int | None]    = mapped_column(Integer, nullable=True)

    created_at:   Mapped[datetime]      = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationship back to parent
    workflow: Mapped["Workflow"] = relationship("Workflow", back_populates="agent_executions")

    def __repr__(self) -> str:
        return f"<AgentExecution agent={self.agent_name} status={self.status}>"
