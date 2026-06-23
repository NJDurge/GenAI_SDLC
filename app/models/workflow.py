"""
workflow.py (model)
-------------------
SQLAlchemy ORM model for the `workflows` table.

One Workflow record = one full SDLC pipeline run.
It tracks the overall status across all 6 agents.
"""

import uuid
from datetime import datetime

from sqlalchemy import String, Text, DateTime, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID

from app.infrastructure.database import Base
from app.core.constants import WorkflowStatus


class Workflow(Base):
    __tablename__ = "workflows"

    # UUID primary key — not guessable unlike auto-increment integers
    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    # The requirement the user submitted
    user_requirement: Mapped[str] = mapped_column(Text, nullable=False)

    # Overall pipeline status
    status: Mapped[str] = mapped_column(
        SAEnum(
            WorkflowStatus.PENDING,
            WorkflowStatus.RUNNING,
            WorkflowStatus.COMPLETED,
            WorkflowStatus.FAILED,
            WorkflowStatus.CANCELLED,
            name="workflow_status_enum",
        ),
        default=WorkflowStatus.PENDING,
        nullable=False,
    )

    # Populated only when the workflow fails
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at:   Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at:   Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # ── Relationships ──────────────────────────────────────────
    # One workflow → many agent executions
    agent_executions: Mapped[list["AgentExecution"]] = relationship(
        "AgentExecution",
        back_populates="workflow",
        cascade="all, delete-orphan",
        order_by="AgentExecution.created_at",
    )

    # One workflow → many audit log entries
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        "AuditLog",
        back_populates="workflow",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Workflow id={self.id} status={self.status}>"
