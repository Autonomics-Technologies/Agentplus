from datetime import timedelta
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.activity import as_utc
from app.core.database import get_db
from app.models import AgentSession, User
from app.models.agent_session import SessionStatus
from app.services.monitoring import (
    build_active_timeline,
    get_period_usage,
    get_primary_organization,
    get_session_activity_events,
    get_user_status,
    serialize_session,
    get_status_thresholds,
    utc_day_start,
    utc_now,
)

router = APIRouter()


@router.get("/dashboard/overview")
def read_overview(session: Session = Depends(get_db)) -> dict[str, Any]:
    now = utc_now()
    today_start = utc_day_start(now)
    tomorrow = today_start + timedelta(days=1)
    organization = get_primary_organization(session)
    if organization is None:
        return {
            "summary": {
                "team_members": 0,
                "active_now": 0,
                "active_seconds_today": 0,
                "sessions_today": 0,
                "long_idle": 0,
            },
            "team": [],
        }

    users = list(
        session.scalars(
            select(User)
            .where(User.organization_id == organization.id, User.is_active.is_(True))
            .order_by(User.name)
        )
    )
    usage = get_period_usage(session, organization.id, today_start, tomorrow)
    sessions_today = session.scalar(
        select(func.count(AgentSession.id)).where(
            AgentSession.organization_id == organization.id,
            AgentSession.started_at >= today_start,
            AgentSession.started_at < tomorrow,
        )
    ) or 0

    team: list[dict[str, Any]] = []
    active_now = 0
    long_idle = 0
    for user in users:
        status, last_activity_at = get_user_status(session, user, now)
        if status.value == "green":
            active_now += 1
        thresholds = get_status_thresholds(session, user.organization_id)
        if last_activity_at and (
            now - as_utc(last_activity_at)
        ).total_seconds() >= thresholds.long_idle_alert_minutes * 60:
            long_idle += 1

        current_session = session.scalar(
            select(AgentSession)
            .where(
                AgentSession.user_id == user.id,
                AgentSession.status == SessionStatus.ACTIVE,
            )
            .order_by(AgentSession.last_activity_at.desc())
            .limit(1)
        )
        team.append(
            {
                "id": str(user.id),
                "name": user.name,
                "role": user.role,
                "current_agent": current_session.agent.name if current_session else None,
                "status": status.value,
                "active_seconds_today": usage["active_by_user"].get(user.id, 0),
                "sessions_today": session.scalar(
                    select(func.count(AgentSession.id)).where(
                        AgentSession.user_id == user.id,
                        AgentSession.started_at >= today_start,
                        AgentSession.started_at < tomorrow,
                    )
                )
                or 0,
                "last_activity_at": last_activity_at,
            }
        )

    return {
        "summary": {
            "team_members": len(users),
            "active_now": active_now,
            "active_seconds_today": usage["active_seconds"],
            "sessions_today": sessions_today,
            "long_idle": long_idle,
        },
        "team": team,
    }


@router.get("/users")
def list_users(session: Session = Depends(get_db)) -> list[dict[str, Any]]:
    organization = get_primary_organization(session)
    if organization is None:
        return []
    users = session.scalars(
        select(User)
        .where(User.organization_id == organization.id, User.is_active.is_(True))
        .order_by(User.name)
    )
    return [
        {"id": str(user.id), "name": user.name, "email": user.email, "role": user.role}
        for user in users
    ]


@router.get("/users/{user_id}/activity")
def read_user_activity(
    user_id: UUID,
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Employee not found.")

    now = utc_now()
    today_start = utc_day_start(now)
    week_start = today_start - timedelta(days=6)
    status, last_activity_at = get_user_status(session, user, now)
    today_usage = get_period_usage(session, user.organization_id, today_start, today_start + timedelta(days=1))
    week_usage = get_period_usage(session, user.organization_id, week_start, now + timedelta(seconds=1))
    recent_sessions = list(
        session.scalars(
            select(AgentSession)
            .where(AgentSession.user_id == user.id)
            .order_by(AgentSession.started_at.desc())
            .limit(12)
        )
    )
    session_durations = [
        max(
            0,
            int(
                (
                    as_utc(item.ended_at or now) - as_utc(item.started_at)
                ).total_seconds()
            ),
        )
        for item in recent_sessions
    ]
    avg_session_seconds = (
        sum(session_durations) // len(session_durations) if session_durations else 0
    )
    sessions_today = session.scalar(
        select(func.count(AgentSession.id)).where(
            AgentSession.user_id == user.id,
            AgentSession.started_at >= today_start,
            AgentSession.started_at < today_start + timedelta(days=1),
        )
    ) or 0
    timeline = build_active_timeline(session, user.id, today_start, now)
    return {
        "user": {
            "id": str(user.id),
            "name": user.name,
            "role": user.role,
            "status": status.value,
            "last_activity_at": last_activity_at,
        },
        "stats": {
            "active_today_seconds": today_usage["active_by_user"].get(user.id, 0),
            "active_week_seconds": week_usage["active_by_user"].get(user.id, 0),
            "sessions_today": sessions_today,
            "average_session_seconds": avg_session_seconds,
        },
        "timeline": timeline,
        "sessions": [serialize_session(item, now) for item in recent_sessions],
        "events": get_session_activity_events(session, user.id),
    }

