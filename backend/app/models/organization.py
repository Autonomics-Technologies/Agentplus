import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.activity_event import ActivityEvent
    from app.models.agent import Agent
    from app.models.agent_session import AgentSession
    from app.models.alert import Alert
    from app.models.status_rule import StatusRule
    from app.models.user import User


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    users: Mapped[list["User"]] = relationship(back_populates="organization")
    agents: Mapped[list["Agent"]] = relationship(back_populates="organization")
    sessions: Mapped[list["AgentSession"]] = relationship(back_populates="organization")
    activity_events: Mapped[list["ActivityEvent"]] = relationship(back_populates="organization")
    status_rule: Mapped["StatusRule | None"] = relationship(
        back_populates="organization", uselist=False
    )
    alerts: Mapped[list["Alert"]] = relationship(back_populates="organization")
