from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Agent, AgentSession, User
from app.schemas.events import ActivityEventCreate, EventType
from app.schemas.monitoring import StartSessionRequest
from app.services.sessions import record_event, start_or_reuse_session, update_session_activity
from app.services.monitoring import get_user_status, utc_now

router = APIRouter()


@router.post("/sessions/start")
def start_session(
    request: StartSessionRequest,
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    user = session.get(User, request.user_id)
    agent = session.get(Agent, request.agent_id)
    if user is None or agent is None or user.organization_id != agent.organization_id:
        raise HTTPException(status_code=404, detail="Employee or agent not found.")

    now = utc_now()
    agent_session, created = start_or_reuse_session(session, user, agent, now)
    session.commit()
    session.refresh(agent_session)
    status, _ = get_user_status(session, user, now)
    return {
        "id": str(agent_session.id),
        "user_id": str(user.id),
        "agent_id": str(agent.id),
        "status": agent_session.status.value,
        "activity_status": status.value,
        "created": created,
        "started_at": agent_session.started_at,
    }


@router.post("/events", status_code=201)
def create_event(
    request: ActivityEventCreate,
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    agent_session = session.get(AgentSession, request.session_id)
    if (
        agent_session is None
        or agent_session.organization_id != request.organization_id
        or agent_session.user_id != request.user_id
        or agent_session.agent_id != request.agent_id
    ):
        raise HTTPException(status_code=404, detail="Session not found.")
    if agent_session.status.value == "completed":
        raise HTTPException(status_code=409, detail="Session has already ended.")

    event = record_event(
        session,
        organization_id=request.organization_id,
        user_id=request.user_id,
        agent_id=request.agent_id,
        session_id=request.session_id,
        event_type=request.event_type,
        occurred_at=request.occurred_at,
        metadata=request.metadata,
    )
    update_session_activity(agent_session, request.event_type, request.occurred_at)
    session.commit()
    session.refresh(event)
    return {
        "id": str(event.id),
        "session_id": str(event.session_id),
        "event_type": event.event_type.value,
        "occurred_at": event.occurred_at,
    }
