import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, Uuid, func, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.activity_event import ActivityEvent
    from app.models.agent_session import AgentSession
    from app.models.alert import Alert
    from app.models.organization import Organization


class Agent(Base):
    __tablename__ = "agents"
    __table_args__ = (Index("ix_agents_organization_id", "organization_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    agent_type: Mapped[str | None] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=true())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    organization: Mapped["Organization"] = relationship(back_populates="agents")
    sessions: Mapped[list["AgentSession"]] = relationship(back_populates="agent")
    activity_events: Mapped[list["ActivityEvent"]] = relationship(back_populates="agent")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="agent")
