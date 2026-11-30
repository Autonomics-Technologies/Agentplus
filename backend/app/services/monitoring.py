from collections import defaultdict
from datetime import datetime, time, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.activity import (
    ActivityStatus,
    as_utc,
    calculate_status,
    event_activity_intervals,
    get_status_rule_config,
    interval_seconds,
    session_intervals,
)
from app.core.config import settings
from app.models import ActivityEvent, Agent, AgentSession, Organization, StatusRule, User
from app.models.agent_session import SessionStatus

PROCESSING_EVENT_TYPES = {"AGENT_STARTED", "LLM_REQUEST", "TOOL_CALLED"}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_day_start(value: datetime) -> datetime:
    normalized = as_utc(value)
    return datetime.combine(normalized.date(), time.min, tzinfo=timezone.utc)


def get_primary_organization(session: Session) -> Organization | None:
    return session.scalar(select(Organization).order_by(Organization.created_at).limit(1))


def get_status_thresholds(
    session: Session,
    organization_id: UUID,
):
    rules = session.scalar(
        select(StatusRule).where(StatusRule.organization_id == organization_id)
    )
    if rules is None:
        return get_status_rule_config()
    return get_status_rule_config(
        rules.active_threshold_minutes,
        rules.recent_idle_threshold_minutes,
        rules.long_idle_alert_minutes,
    )


def is_user_processing(
    session: Session,
    user_id: UUID,
) -> bool:
    active_sessions = list(
        session.scalars(
            select(AgentSession).where(
                AgentSession.user_id == user_id,
                AgentSession.status == SessionStatus.ACTIVE,
            )
        )
    )
    if not active_sessions:
        return False

    latest_by_session: dict[UUID, str] = {}
    events = session.execute(
        select(ActivityEvent.session_id, ActivityEvent.event_type)
        .where(
            ActivityEvent.session_id.in_([item.id for item in active_sessions]),
        )
        .order_by(ActivityEvent.occurred_at.desc())
    )
    for session_id, event_type in events:
        latest_by_session.setdefault(session_id, event_type.value)
    return any(event_type in PROCESSING_EVENT_TYPES for event_type in latest_by_session.values())


def get_user_status(
    session: Session,
    user: User,
    now: datetime,
) -> tuple[ActivityStatus, datetime | None]:
    latest_event = session.scalar(
        select(ActivityEvent)
        .where(ActivityEvent.user_id == user.id)
        .order_by(ActivityEvent.occurred_at.desc())
        .limit(1)
    )
    last_activity_at = latest_event.occurred_at if latest_event else None
    thresholds = get_status_thresholds(session, user.organization_id)
    status = calculate_status(
        last_activity_at,
        now,
        thresholds,
        is_processing=is_user_processing(session, user.id),
    )
    return status, last_activity_at


def get_period_usage(
    session: Session,
    organization_id: UUID,
    start: datetime,
    end: datetime,
) -> dict[str, Any]:
    event_rows = session.execute(
        select(
            ActivityEvent.user_id,
            ActivityEvent.agent_id,
            ActivityEvent.occurred_at,
            AgentSession.ended_at,
        )
        .join(AgentSession, AgentSession.id == ActivityEvent.session_id)
        .where(
            ActivityEvent.organization_id == organization_id,
            ActivityEvent.occurred_at < end,
            ActivityEvent.occurred_at >= start - timedelta(minutes=settings.activity_window_minutes),
        )
        .order_by(ActivityEvent.occurred_at)
    )

    user_events: dict[UUID, list[tuple[datetime, datetime | None]]] = defaultdict(list)
    agent_user_events: dict[
        tuple[UUID, UUID], list[tuple[datetime, datetime | None]]
    ] = defaultdict(list)
    for user_id, agent_id, occurred_at, session_end in event_rows:
        event = (occurred_at, session_end)
        user_events[user_id].append(event)
        agent_user_events[(agent_id, user_id)].append(event)

    active_by_user = {
        user_id: interval_seconds(
            event_activity_intervals(
                events,
                settings.activity_window_minutes,
                start,
                end,
            )
        )
        for user_id, events in user_events.items()
    }
    active_by_agent: dict[UUID, int] = defaultdict(int)
    for (agent_id, _user_id), events in agent_user_events.items():
        active_by_agent[agent_id] += interval_seconds(
            event_activity_intervals(
                events,
                settings.activity_window_minutes,
                start,
                end,
            )
        )
    active_seconds = sum(active_by_user.values())

    session_rows = session.execute(
        select(AgentSession.user_id, AgentSession.started_at, AgentSession.ended_at)
        .where(
            AgentSession.organization_id == organization_id,
            AgentSession.started_at < end,
            (AgentSession.ended_at.is_(None)) | (AgentSession.ended_at > start),
        )
    )
    sessions_by_user: dict[UUID, list[tuple[datetime, datetime | None]]] = defaultdict(list)
    for user_id, started_at, ended_at in session_rows:
        interval = (started_at, ended_at)
        sessions_by_user[user_id].append(interval)

    session_seconds_by_user = {
        user_id: interval_seconds(session_intervals(items, start, end))
        for user_id, items in sessions_by_user.items()
    }
    session_seconds = sum(session_seconds_by_user.values())
    idle_seconds = max(0, session_seconds - active_seconds)

    return {
        "active_seconds": active_seconds,
        "idle_seconds": idle_seconds,
        "active_by_user": active_by_user,
        "active_by_agent": active_by_agent,
        "session_seconds_by_user": session_seconds_by_user,
        "session_seconds": session_seconds,
    }


def serialize_session(agent_session: AgentSession, now: datetime) -> dict[str, Any]:
    active_until = agent_session.ended_at or now
    duration = max(
        0,
        int((as_utc(active_until) - as_utc(agent_session.started_at)).total_seconds()),
    )
    return {
        "id": str(agent_session.id),
        "agent_id": str(agent_session.agent_id),
        "agent_name": agent_session.agent.name,
        "started_at": agent_session.started_at,
        "ended_at": agent_session.ended_at,
        "last_activity_at": agent_session.last_activity_at,
        "duration_seconds": duration,
        "status": agent_session.status.value,
    }


def build_active_timeline(
    session: Session,
    user_id: UUID,
    start: datetime,
    end: datetime,
) -> list[dict[str, datetime]]:
    event_rows = session.execute(
        select(ActivityEvent.occurred_at, AgentSession.ended_at)
        .join(AgentSession, AgentSession.id == ActivityEvent.session_id)
        .where(
            ActivityEvent.user_id == user_id,
            ActivityEvent.occurred_at < end,
            ActivityEvent.occurred_at >= start - timedelta(minutes=settings.activity_window_minutes),
        )
        .order_by(ActivityEvent.occurred_at)
    )
    intervals = event_activity_intervals(
        list(event_rows),
        settings.activity_window_minutes,
        start,
        end,
    )
    return [{"start": interval_start, "end": interval_end} for interval_start, interval_end in intervals]


def get_session_activity_events(
    session: Session,
    user_id: UUID,
    limit: int = 30,
) -> list[dict[str, Any]]:
    rows = session.execute(
        select(ActivityEvent, Agent.name)
        .join(Agent, Agent.id == ActivityEvent.agent_id)
        .where(ActivityEvent.user_id == user_id)
        .order_by(ActivityEvent.occurred_at.desc())
        .limit(limit)
    )
    return [
        {
            "id": str(event.id),
            "event_type": event.event_type.value,
            "occurred_at": event.occurred_at,
            "agent_name": agent_name,
            "metadata": event.event_metadata,
        }
        for event, agent_name in rows
    ]
