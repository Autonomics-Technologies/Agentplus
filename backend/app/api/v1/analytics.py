from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Agent, AgentSession, User
from app.services.monitoring import get_period_usage, get_primary_organization, utc_day_start, utc_now

router = APIRouter()


def build_day(
    session: Session,
    organization_id,
    day_start: datetime,
    day_end: datetime,
) -> dict[str, Any]:
    usage = get_period_usage(session, organization_id, day_start, day_end)
    sessions = session.scalar(
        select(func.count(AgentSession.id)).where(
            AgentSession.organization_id == organization_id,
            AgentSession.started_at >= day_start,
            AgentSession.started_at < day_end,
        )
    ) or 0
    return {
        "date": day_start.date().isoformat(),
        "active_seconds": usage["active_seconds"],
        "idle_seconds": usage["idle_seconds"],
        "sessions": sessions,
    }


@router.get("/analytics/daily")
def read_daily_analytics(
    report_date: date | None = Query(default=None, alias="date"),
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    organization = get_primary_organization(session)
    if organization is None:
        return {"date": None, "active_seconds": 0, "idle_seconds": 0, "sessions": 0}
    day = report_date or utc_now().date()
    day_start = datetime.combine(day, time.min, tzinfo=timezone.utc)
    return build_day(session, organization.id, day_start, day_start + timedelta(days=1))


@router.get("/analytics/weekly")
def read_weekly_analytics(session: Session = Depends(get_db)) -> dict[str, Any]:
    organization = get_primary_organization(session)
    if organization is None:
        return {
            "days": [],
            "employees": [],
            "agents": [],
            "totals": {"active_seconds": 0, "idle_seconds": 0, "sessions": 0},
        }

    now = utc_now()
    today_start = utc_day_start(now)
    week_start = today_start - timedelta(days=6)
    day_rows = [
        build_day(
            session,
            organization.id,
            day_start,
            min(day_start + timedelta(days=1), now + timedelta(seconds=1)),
        )
        for day_start in (
            week_start + timedelta(days=offset)
            for offset in range(7)
        )
    ]
    week_usage = get_period_usage(session, organization.id, week_start, now + timedelta(seconds=1))
    week_sessions = session.scalar(
        select(func.count(AgentSession.id)).where(
            AgentSession.organization_id == organization.id,
            AgentSession.started_at >= week_start,
            AgentSession.started_at < now + timedelta(seconds=1),
        )
    ) or 0
    users = session.scalars(
        select(User).where(User.organization_id == organization.id, User.is_active.is_(True)).order_by(User.name)
    )
    agents = session.scalars(
        select(Agent).where(Agent.organization_id == organization.id, Agent.is_active.is_(True)).order_by(Agent.name)
    )
    return {
        "days": day_rows,
        "employees": [
            {
                "id": str(user.id),
                "name": user.name,
                "active_seconds": week_usage["active_by_user"].get(user.id, 0),
            }
            for user in users
        ],
        "agents": [
            {
                "id": str(agent.id),
                "name": agent.name,
                "active_seconds": week_usage["active_by_agent"].get(agent.id, 0),
            }
            for agent in agents
        ],
        "totals": {
            "active_seconds": week_usage["active_seconds"],
            "idle_seconds": week_usage["idle_seconds"],
            "sessions": week_sessions,
        },
    }
