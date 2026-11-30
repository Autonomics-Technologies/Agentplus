from datetime import timedelta
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import ActivityEvent, Agent, AgentSession
from app.models.agent_session import SessionStatus
from app.services.monitoring import (
    get_period_usage,
    get_primary_organization,
    get_user_status,
    utc_day_start,
    utc_now,
)

router = APIRouter()


@router.get("/agents")
def list_agents(session: Session = Depends(get_db)) -> list[dict[str, Any]]:
    organization = get_primary_organization(session)
    if organization is None:
        return []

    now = utc_now()
    today_start = utc_day_start(now)
    tomorrow = today_start + timedelta(days=1)
    usage = get_period_usage(session, organization.id, today_start, tomorrow)
    agents = session.scalars(
        select(Agent)
        .where(Agent.organization_id == organization.id, Agent.is_active.is_(True))
        .order_by(Agent.name)
    )
    results: list[dict[str, Any]] = []
    for agent in agents:
        latest_activity = session.scalar(
            select(ActivityEvent.occurred_at)
            .where(ActivityEvent.agent_id == agent.id)
            .order_by(ActivityEvent.occurred_at.desc())
            .limit(1)
        )
        today_sessions = session.scalars(
            select(AgentSession).where(
                AgentSession.agent_id == agent.id,
                AgentSession.started_at >= today_start,
                AgentSession.started_at < tomorrow,
            )
        ).all()
        active_sessions = session.scalars(
            select(AgentSession)
            .where(
                AgentSession.agent_id == agent.id,
                AgentSession.status == SessionStatus.ACTIVE,
            )
            .order_by(AgentSession.last_activity_at.desc())
        )
        active_session_count = 0
        for agent_session in active_sessions:
            status, _ = get_user_status(session, agent_session.user, now)
            if status.value == "green":
                active_session_count += 1

        results.append(
            {
                "id": str(agent.id),
                "name": agent.name,
                "description": agent.description,
                "users_today": session.scalar(
                    select(func.count(func.distinct(AgentSession.user_id))).where(
                        AgentSession.agent_id == agent.id,
                        AgentSession.started_at >= today_start,
                        AgentSession.started_at < tomorrow,
                    )
                )
                or 0,
                "active_sessions": active_session_count,
                "usage_seconds_today": usage["active_by_agent"].get(agent.id, 0),
                "sessions_today": len(today_sessions),
                "last_activity_at": latest_activity,
            }
        )
    return results
