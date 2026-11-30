import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum as SqlEnum, ForeignKey, Index, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.activity_event import ActivityEvent
    from app.models.agent import Agent
    from app.models.alert import Alert
    from app.models.organization import Organization
    from app.models.user import User


class SessionStatus(str, Enum):
    ACTIVE = "active"
    COMPLETED = "completed"


class AgentSession(Base):
    __tablename__ = "agent_sessions"
    __table_args__ = (
        Index("ix_agent_sessions_organization_started", "organization_id", "started_at"),
        Index("ix_agent_sessions_user_started", "user_id", "started_at"),
        Index("ix_agent_sessions_agent_started", "agent_id", "started_at"),
        Index("ix_agent_sessions_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("agents.id", ondelete="RESTRICT"), nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[SessionStatus] = mapped_column(
        SqlEnum(
            SessionStatus,
            name="session_status",
            values_callable=lambda enum_values: [item.value for item in enum_values],
        ),
        nullable=False,
        default=SessionStatus.ACTIVE,
        server_default=SessionStatus.ACTIVE.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    organization: Mapped["Organization"] = relationship(back_populates="sessions")
    user: Mapped["User"] = relationship(back_populates="sessions")
    agent: Mapped["Agent"] = relationship(back_populates="sessions")
    activity_events: Mapped[list["ActivityEvent"]] = relationship(back_populates="session")
    alerts: Mapped[list["Alert"]] = relationship(back_populates="session")
