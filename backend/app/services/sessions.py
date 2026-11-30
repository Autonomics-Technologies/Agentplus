from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.activity import as_utc
from app.models import ActivityEvent, Agent, AgentSession, User
from app.models.agent_session import SessionStatus
from app.schemas.events import EventType
from app.services.monitoring import get_status_thresholds


def record_event(
    session: Session,
    *,
    organization_id,
    user_id,
    agent_id,
    session_id,
    event_type: EventType,
    occurred_at: datetime,
    metadata: dict | None = None,
) -> ActivityEvent:
    event = ActivityEvent(
        id=uuid4(),
        organization_id=organization_id,
        user_id=user_id,
        agent_id=agent_id,
        session_id=session_id,
        event_type=event_type,
        occurred_at=occurred_at,
        event_metadata=metadata or {},
    )
    session.add(event)
    return event


def start_or_reuse_session(
    session: Session,
    user: User,
    agent: Agent,
    now: datetime,
) -> tuple[AgentSession, bool]:
    active_sessions = list(
        session.scalars(
            select(AgentSession)
            .where(
                AgentSession.user_id == user.id,
                AgentSession.status == SessionStatus.ACTIVE,
            )
            .order_by(AgentSession.last_activity_at.desc())
        )
    )
    thresholds = get_status_thresholds(session, user.organization_id)

    reusable = next(
        (
            active
            for active in active_sessions
            if active.agent_id == agent.id
            and (
                now - as_utc(active.last_activity_at)
            ).total_seconds() <= thresholds.recent_idle_threshold_minutes * 60
        ),
        None,
    )
    if reusable is not None:
        return reusable, False

    for active in active_sessions:
        active.status = SessionStatus.COMPLETED
        active.ended_at = now
        record_event(
            session,
            organization_id=user.organization_id,
            user_id=user.id,
            agent_id=active.agent_id,
            session_id=active.id,
            event_type=EventType.SESSION_ENDED,
            occurred_at=now,
        )

    agent_session = AgentSession(
        id=uuid4(),
        organization_id=user.organization_id,
        user_id=user.id,
        agent_id=agent.id,
        started_at=now,
        last_activity_at=now,
        status=SessionStatus.ACTIVE,
    )
    session.add(agent_session)
    session.flush()
    record_event(
        session,
        organization_id=user.organization_id,
        user_id=user.id,
        agent_id=agent.id,
        session_id=agent_session.id,
        event_type=EventType.SESSION_STARTED,
        occurred_at=now,
    )
    return agent_session, True


def update_session_activity(
    agent_session: AgentSession,
    event_type: EventType,
    occurred_at: datetime,
) -> None:
    if event_type is EventType.SESSION_ENDED:
        agent_session.status = SessionStatus.COMPLETED
        agent_session.ended_at = occurred_at
        return
    if as_utc(occurred_at) > as_utc(agent_session.last_activity_at):
        agent_session.last_activity_at = occurred_at
