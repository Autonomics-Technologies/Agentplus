import random
from datetime import datetime, timedelta, timezone
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.models import ActivityEvent, Agent, AgentSession, Alert, Organization, StatusRule, User
from app.models.agent_session import SessionStatus
from app.schemas.events import EventType

ORGANIZATION_NAME = "Demo Company"
USERS = (
    ("Sarah Mitchell", "sarah.mitchell@example.com", "Research Analyst"),
    ("James Carter", "james.carter@example.com", "Operations Specialist"),
    ("Daniel Roberts", "daniel.roberts@example.com", "Document Specialist"),
    ("Emma Wilson", "emma.wilson@example.com", "Customer Support"),
)
AGENTS = ("Research Agent", "Document Agent", "Support Agent")
CURRENT_ACTIVITY_AGE_MINUTES = {
    "sarah.mitchell@example.com": 0.3,
    "james.carter@example.com": 1.5,
    "daniel.roberts@example.com": 18,
    "emma.wilson@example.com": 47,
}


def stable_id(value: str) -> UUID:
    return uuid5(NAMESPACE_URL, f"agentpulse/demo/{value}")


def add_event(
    session,
    *,
    identifier: str,
    organization_id: UUID,
    user_id: UUID,
    agent_id: UUID,
    session_id: UUID,
    event_type: EventType,
    occurred_at: datetime,
    metadata: dict | None = None,
) -> None:
    event_id = stable_id(identifier)
    if session.get(ActivityEvent, event_id) is None:
        session.add(
            ActivityEvent(
                id=event_id,
                organization_id=organization_id,
                user_id=user_id,
                agent_id=agent_id,
                session_id=session_id,
                event_type=event_type,
                occurred_at=occurred_at,
                event_metadata=metadata or {},
            )
        )


def seed_historical_activity(
    session,
    organization_id: UUID,
    users: list[User],
    agents: list[Agent],
    now: datetime,
) -> None:
    today = now.date()
    for day_offset in range(6, -1, -1):
        work_date = today - timedelta(days=day_offset)
        for user_index, user in enumerate(users):
            rng = random.Random(f"{work_date}:{user.email}")
            session_count = rng.randint(2, 4)
            cursor = datetime.combine(
                work_date,
                datetime.min.time(),
                tzinfo=timezone.utc,
            ) + timedelta(hours=8, minutes=rng.randint(0, 40))

            for session_index in range(session_count):
                started_at = cursor + timedelta(minutes=rng.randint(10, 25))
                duration_minutes = rng.randint(30, 65)
                ended_at = started_at + timedelta(minutes=duration_minutes)
                if started_at >= now:
                    continue
                ended_at = min(ended_at, now)
                agent = agents[(user_index + session_index + day_offset) % len(agents)]
                session_key = f"history/{work_date}/{user.email}/{session_index}"
                session_id = stable_id(f"{session_key}/session")

                if session.get(AgentSession, session_id) is None:
                    session.add(
                        AgentSession(
                            id=session_id,
                            organization_id=organization_id,
                            user_id=user.id,
                            agent_id=agent.id,
                            started_at=started_at,
                            ended_at=ended_at,
                            last_activity_at=ended_at,
                            status=SessionStatus.COMPLETED,
                        )
                    )

                add_event(
                    session,
                    identifier=f"{session_key}/started",
                    organization_id=organization_id,
                    user_id=user.id,
                    agent_id=agent.id,
                    session_id=session_id,
                    event_type=EventType.SESSION_STARTED,
                    occurred_at=started_at,
                )
                interactions = rng.randint(3, 5)
                for interaction in range(interactions):
                    prompt_at = started_at + timedelta(
                        minutes=min(
                            3 + interaction * rng.randint(7, 11),
                            max(4, duration_minutes - 8),
                        )
                    )
                    event_group = f"{session_key}/interaction/{interaction}"
                    events = (
                        (EventType.PROMPT_SENT, prompt_at, {"input_length": rng.randint(45, 280)}),
                        (EventType.AGENT_STARTED, prompt_at + timedelta(seconds=2), {"mode": "demo"}),
                        (EventType.TOOL_CALLED, prompt_at + timedelta(seconds=8), {"tool": "search"}),
                        (EventType.AGENT_RESPONSE, prompt_at + timedelta(seconds=25), {"mode": "demo"}),
                        (EventType.AGENT_COMPLETED, prompt_at + timedelta(seconds=26), {"mode": "demo"}),
                    )
                    for event_index, (event_type, event_time, metadata) in enumerate(events):
                        if event_time > ended_at:
                            continue
                        add_event(
                            session,
                            identifier=f"{event_group}/{event_index}",
                            organization_id=organization_id,
                            user_id=user.id,
                            agent_id=agent.id,
                            session_id=session_id,
                            event_type=event_type,
                            occurred_at=event_time,
                            metadata=metadata,
                        )

                add_event(
                    session,
                    identifier=f"{session_key}/ended",
                    organization_id=organization_id,
                    user_id=user.id,
                    agent_id=agent.id,
                    session_id=session_id,
                    event_type=EventType.SESSION_ENDED,
                    occurred_at=ended_at,
                )
                cursor = ended_at + timedelta(minutes=rng.randint(15, 35))


def seed_current_activity(
    session,
    organization_id: UUID,
    users: list[User],
    agents: list[Agent],
    now: datetime,
) -> None:
    for index, user in enumerate(users):
        agent = agents[index % len(agents)]
        age = CURRENT_ACTIVITY_AGE_MINUTES[user.email]
        last_activity = now - timedelta(minutes=age)
        started_at = last_activity - timedelta(minutes=22)
        session_id = stable_id(f"current/{now.date()}/{user.email}/session")
        if session.get(AgentSession, session_id) is None:
            session.add(
                AgentSession(
                    id=session_id,
                    organization_id=organization_id,
                    user_id=user.id,
                    agent_id=agent.id,
                    started_at=started_at,
                    last_activity_at=last_activity,
                    status=SessionStatus.ACTIVE,
                )
            )
        add_event(
            session,
            identifier=f"current/{now.date()}/{user.email}/started",
            organization_id=organization_id,
            user_id=user.id,
            agent_id=agent.id,
            session_id=session_id,
            event_type=EventType.SESSION_STARTED,
            occurred_at=started_at,
        )
        add_event(
            session,
            identifier=f"current/{now.date()}/{user.email}/completed",
            organization_id=organization_id,
            user_id=user.id,
            agent_id=agent.id,
            session_id=session_id,
            event_type=EventType.AGENT_COMPLETED,
            occurred_at=last_activity,
            metadata={"mode": "demo"},
        )


def seed_alerts(
    session,
    organization_id: UUID,
    users: list[User],
    agents: list[Agent],
    now: datetime,
) -> None:
    user_by_email = {user.email: user for user in users}
    agent_by_name = {agent.name: agent for agent in agents}
    alert_rows = (
        (user_by_email["daniel.roberts@example.com"], agent_by_name["Document Agent"], 2, True),
        (user_by_email["emma.wilson@example.com"], agent_by_name["Support Agent"], 1, False),
    )
    for user, agent, days_ago, resolved in alert_rows:
        triggered_at = now - timedelta(days=days_ago, hours=1)
        identifier = stable_id(f"alert/{user.email}/{triggered_at.date()}")
        if session.get(Alert, identifier) is not None:
            continue
        session.add(
            Alert(
                id=identifier,
                organization_id=organization_id,
                user_id=user.id,
                agent_id=agent.id,
                alert_type="LONG_IDLE",
                message=f"No agent activity for {47 if user == users[3] else 18} minutes",
                triggered_at=triggered_at,
                resolved_at=triggered_at + timedelta(minutes=20) if resolved else None,
                is_resolved=resolved,
                alert_metadata={"source": "demo_seed"},
            )
        )


def seed_development_data() -> None:
    if SessionLocal is None:
        raise RuntimeError("DATABASE_URL must be configured before seeding")

    now = datetime.now(timezone.utc)
    with SessionLocal.begin() as session:
        organization = session.scalar(
            select(Organization).where(Organization.name == ORGANIZATION_NAME).limit(1)
        )
        if organization is None:
            organization = Organization(
                id=stable_id("organization/demo-company"),
                name=ORGANIZATION_NAME,
            )
            session.add(organization)
            session.flush()

        for name, email, role in USERS:
            user = session.scalar(
                select(User).where(
                    User.organization_id == organization.id,
                    User.email == email,
                )
            )
            if user is None:
                session.add(
                    User(
                        id=stable_id(f"user/{email}"),
                        organization_id=organization.id,
                        name=name,
                        email=email,
                        role=role,
                    )
                )
        session.flush()

        seeded_users = list(
            session.scalars(
                select(User)
                .where(User.organization_id == organization.id)
                .order_by(User.name)
            )
        )
        for name in AGENTS:
            agent = session.scalar(
                select(Agent).where(
                    Agent.organization_id == organization.id,
                    Agent.name == name,
                )
            )
            if agent is None:
                session.add(
                    Agent(
                        id=stable_id(f"agent/{name.casefold()}"),
                        organization_id=organization.id,
                        name=name,
                        description=f"Demonstration workspace for {name.lower()} tasks.",
                    )
                )
        session.flush()
        seeded_agents = list(
            session.scalars(
                select(Agent)
                .where(Agent.organization_id == organization.id)
                .order_by(Agent.name)
            )
        )

        status_rule = session.scalar(
            select(StatusRule).where(StatusRule.organization_id == organization.id)
        )
        if status_rule is None:
            session.add(
                StatusRule(
                    organization_id=organization.id,
                    active_threshold_minutes=settings.active_threshold_minutes,
                    recent_idle_threshold_minutes=settings.recent_idle_threshold_minutes,
                    long_idle_alert_minutes=settings.long_idle_alert_minutes,
                )
            )
        else:
            status_rule.active_threshold_minutes = settings.active_threshold_minutes
            status_rule.recent_idle_threshold_minutes = settings.recent_idle_threshold_minutes
            status_rule.long_idle_alert_minutes = settings.long_idle_alert_minutes

        seed_historical_activity(session, organization.id, seeded_users, seeded_agents, now)
        seed_current_activity(session, organization.id, seeded_users, seeded_agents, now)
        seed_alerts(session, organization.id, seeded_users, seeded_agents, now)

    print("Development seed data and seven days of sample activity are present.")


if __name__ == "__main__":
    seed_development_data()
