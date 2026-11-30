import time
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Agent, User
from app.schemas.events import EventType
from app.schemas.monitoring import DemoAgentMessageRequest
from app.services.sessions import record_event, start_or_reuse_session, update_session_activity
from app.services.monitoring import utc_now

router = APIRouter()

MOCK_RESPONSE = (
    "I’ve organized the request into a concise summary with key findings, "
    "recommended next steps, and points that may need follow-up."
)


@router.post("/demo-agent/message")
def send_demo_message(
    request: DemoAgentMessageRequest,
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    user = session.get(User, request.user_id)
    agent = session.get(Agent, request.agent_id)
    if user is None or agent is None or user.organization_id != agent.organization_id:
        raise HTTPException(status_code=404, detail="Employee or agent not found.")
    if not user.is_active or not agent.is_active:
        raise HTTPException(status_code=409, detail="Employee or agent is inactive.")

    started_at = utc_now()
    agent_session, created = start_or_reuse_session(session, user, agent, started_at)
    record_event(
        session,
        organization_id=user.organization_id,
        user_id=user.id,
        agent_id=agent.id,
        session_id=agent_session.id,
        event_type=EventType.PROMPT_SENT,
        occurred_at=started_at,
        metadata={"input_length": len(request.message)},
    )
    record_event(
        session,
        organization_id=user.organization_id,
        user_id=user.id,
        agent_id=agent.id,
        session_id=agent_session.id,
        event_type=EventType.AGENT_STARTED,
        occurred_at=started_at,
        metadata={"mode": "demo"},
    )
    update_session_activity(agent_session, EventType.AGENT_STARTED, started_at)
    session.commit()
    session.refresh(agent_session)

    time.sleep(0.7)

    completed_at = utc_now()
    record_event(
        session,
        organization_id=user.organization_id,
        user_id=user.id,
        agent_id=agent.id,
        session_id=agent_session.id,
        event_type=EventType.AGENT_RESPONSE,
        occurred_at=completed_at,
        metadata={"mode": "demo"},
    )
    completed_event = record_event(
        session,
        organization_id=user.organization_id,
        user_id=user.id,
        agent_id=agent.id,
        session_id=agent_session.id,
        event_type=EventType.AGENT_COMPLETED,
        occurred_at=completed_at,
        metadata={"processing_duration_ms": int((completed_at - started_at).total_seconds() * 1000)},
    )
    update_session_activity(agent_session, EventType.AGENT_COMPLETED, completed_at)
    session.commit()
    session.refresh(completed_event)

    return {
        "session_id": str(agent_session.id),
        "session_created": created,
        "response": MOCK_RESPONSE,
        "activity_status": "green",
        "event_count": 5 if created else 4,
    }
