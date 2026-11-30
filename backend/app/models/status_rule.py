import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, Uuid, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.organization import Organization


class StatusRule(Base):
    __tablename__ = "status_rules"
    __table_args__ = (
        UniqueConstraint("organization_id", name="uq_status_rules_organization"),
        CheckConstraint("active_threshold_minutes > 0", name="active_threshold_positive"),
        CheckConstraint(
            "recent_idle_threshold_minutes > active_threshold_minutes",
            name="recent_idle_after_active",
        ),
        CheckConstraint(
            "long_idle_alert_minutes > recent_idle_threshold_minutes",
            name="long_idle_after_recent_idle",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False
    )
    active_threshold_minutes: Mapped[int] = mapped_column(
        Integer, nullable=False, default=5, server_default="5"
    )
    recent_idle_threshold_minutes: Mapped[int] = mapped_column(
        Integer, nullable=False, default=15, server_default="15"
    )
    long_idle_alert_minutes: Mapped[int] = mapped_column(
        Integer, nullable=False, default=45, server_default="45"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    organization: Mapped["Organization"] = relationship(back_populates="status_rule")
