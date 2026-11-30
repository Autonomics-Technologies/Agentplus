"""Create Phase 2 organization, monitoring, and alert tables.

Revision ID: 0001_phase_2
Revises:
Create Date: 2026-11-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_phase_2"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


event_type = postgresql.ENUM(
    "SESSION_STARTED",
    "PROMPT_SENT",
    "AGENT_STARTED",
    "LLM_REQUEST",
    "TOOL_CALLED",
    "AGENT_RESPONSE",
    "AGENT_COMPLETED",
    "USER_FOLLOWUP",
    "SESSION_ENDED",
    name="activity_event_type",
    create_type=False,
)
session_status = postgresql.ENUM("active", "completed", name="session_status", create_type=False)


def upgrade() -> None:
    bind = op.get_bind()
    session_status.create(bind, checkfirst=True)
    event_type.create(bind, checkfirst=True)

    op.create_table(
        "organizations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_organizations"),
    )
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("role", sa.String(length=100), nullable=True),
        sa.Column("timezone", sa.String(length=100), server_default="UTC", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_users_organization_id_organizations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("organization_id", "email", name="uq_users_organization_email"),
    )
    op.create_index("ix_users_organization_id", "users", ["organization_id"], unique=False)

    op.create_table(
        "agents",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("agent_type", sa.String(length=100), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_agents_organization_id_organizations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_agents"),
    )
    op.create_index("ix_agents_organization_id", "agents", ["organization_id"], unique=False)

    op.create_table(
        "agent_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_activity_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", session_status, server_default="active", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_agent_sessions_organization_id_organizations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_agent_sessions_user_id_users", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"], ["agents.id"], name="fk_agent_sessions_agent_id_agents", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_agent_sessions"),
    )
    op.create_index(
        "ix_agent_sessions_organization_started",
        "agent_sessions",
        ["organization_id", "started_at"],
        unique=False,
    )
    op.create_index("ix_agent_sessions_user_started", "agent_sessions", ["user_id", "started_at"], unique=False)
    op.create_index("ix_agent_sessions_agent_started", "agent_sessions", ["agent_id", "started_at"], unique=False)
    op.create_index("ix_agent_sessions_status", "agent_sessions", ["status"], unique=False)

    op.create_table(
        "activity_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event_type", event_type, nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_activity_events_organization_id_organizations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_activity_events_user_id_users", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"], ["agents.id"], name="fk_activity_events_agent_id_agents", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["agent_sessions.id"],
            name="fk_activity_events_session_id_agent_sessions",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_activity_events"),
    )
    op.create_index(
        "ix_activity_events_organization_occurred",
        "activity_events",
        ["organization_id", "occurred_at"],
        unique=False,
    )
    op.create_index("ix_activity_events_user_occurred", "activity_events", ["user_id", "occurred_at"], unique=False)
    op.create_index("ix_activity_events_agent_occurred", "activity_events", ["agent_id", "occurred_at"], unique=False)
    op.create_index(
        "ix_activity_events_session_occurred", "activity_events", ["session_id", "occurred_at"], unique=False
    )

    op.create_table(
        "status_rules",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("active_threshold_minutes", sa.Integer(), server_default="5", nullable=False),
        sa.Column("recent_idle_threshold_minutes", sa.Integer(), server_default="15", nullable=False),
        sa.Column("long_idle_alert_minutes", sa.Integer(), server_default="45", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("active_threshold_minutes > 0", name="ck_status_rules_active_threshold_positive"),
        sa.CheckConstraint(
            "recent_idle_threshold_minutes > active_threshold_minutes",
            name="ck_status_rules_recent_idle_after_active",
        ),
        sa.CheckConstraint(
            "long_idle_alert_minutes > recent_idle_threshold_minutes",
            name="ck_status_rules_long_idle_after_recent_idle",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_status_rules_organization_id_organizations",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_status_rules"),
        sa.UniqueConstraint("organization_id", name="uq_status_rules_organization"),
    )

    op.create_table(
        "alerts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("alert_type", sa.String(length=100), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("triggered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_resolved", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_alerts_organization_id_organizations",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_alerts_user_id_users", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"], ["agents.id"], name="fk_alerts_agent_id_agents", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["session_id"], ["agent_sessions.id"], name="fk_alerts_session_id_agent_sessions", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_alerts"),
    )
    op.create_index("ix_alerts_organization_triggered", "alerts", ["organization_id", "triggered_at"], unique=False)
    op.create_index("ix_alerts_user_triggered", "alerts", ["user_id", "triggered_at"], unique=False)
    op.create_index("ix_alerts_is_resolved", "alerts", ["is_resolved"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_alerts_is_resolved", table_name="alerts")
    op.drop_index("ix_alerts_user_triggered", table_name="alerts")
    op.drop_index("ix_alerts_organization_triggered", table_name="alerts")
    op.drop_table("alerts")

    op.drop_table("status_rules")

    op.drop_index("ix_activity_events_session_occurred", table_name="activity_events")
    op.drop_index("ix_activity_events_agent_occurred", table_name="activity_events")
    op.drop_index("ix_activity_events_user_occurred", table_name="activity_events")
    op.drop_index("ix_activity_events_organization_occurred", table_name="activity_events")
    op.drop_table("activity_events")

    op.drop_index("ix_agent_sessions_status", table_name="agent_sessions")
    op.drop_index("ix_agent_sessions_agent_started", table_name="agent_sessions")
    op.drop_index("ix_agent_sessions_user_started", table_name="agent_sessions")
    op.drop_index("ix_agent_sessions_organization_started", table_name="agent_sessions")
    op.drop_table("agent_sessions")

    op.drop_index("ix_agents_organization_id", table_name="agents")
    op.drop_table("agents")

    op.drop_index("ix_users_organization_id", table_name="users")
    op.drop_table("users")
    op.drop_table("organizations")

    event_type.drop(op.get_bind(), checkfirst=True)
    session_status.drop(op.get_bind(), checkfirst=True)
