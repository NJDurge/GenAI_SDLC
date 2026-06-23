"""
audit_log.py (model)
--------------------
Audit trail for significant system events.

Every time something important happens (workflow started,
agent failed, etc.) we insert one row here.
This gives us a chronological history that's useful for:
  - Debugging
  - Compliance
  - Understanding system behaviour
"""

import uuid
from datetime import datetime

from sqlalchemy import String, Text, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.infrastructure.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )

    # Optional: which workflow triggered this event
    workflow_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("workflows.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Short event type string, e.g. "workflow_started", "agent_completed"
    event_type:  Mapped[str]      = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text,       nullable=True)

    # Any extra context (flexible JSON storage)
    extra_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
        index=True,
    )

    workflow: Mapped["Workflow | None"] = relationship("Workflow", back_populates="audit_logs")

    def __repr__(self) -> str:
        return f"<AuditLog event={self.event_type} workflow={self.workflow_id}>"
