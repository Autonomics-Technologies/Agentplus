import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, Enum as SqlEnum, ForeignKey, Index, JSON, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.schemas.events import EventType

if TYPE_CHECKING:
    from app.models.agent import Agent
    from app.models.agent_session import AgentSession
    from app.models.organization import Organization
    from app.models.user import User


class ActivityEvent(Base):
    __tablename__ = "activity_events"
    __table_args__ = (
        Index("ix_activity_events_organization_occurred", "organization_id", "occurred_at"),
        Index("ix_activity_events_user_occurred", "user_id", "occurred_at"),
        Index("ix_activity_events_agent_occurred", "agent_id", "occurred_at"),
        Index("ix_activity_events_session_occurred", "session_id", "occurred_at"),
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
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("agent_sessions.id", ondelete="RESTRICT"), nullable=False
    )
    event_type: Mapped[EventType] = mapped_column(
        SqlEnum(
            EventType,
            name="activity_event_type",
            values_callable=lambda enum_values: [item.value for item in enum_values],
        ),
        nullable=False,
    )
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    event_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    organization: Mapped["Organization"] = relationship(back_populates="activity_events")
    user: Mapped["User"] = relationship(back_populates="activity_events")
    agent: Mapped["Agent"] = relationship(back_populates="activity_events")
    session: Mapped["AgentSession"] = relationship(back_populates="activity_events")
