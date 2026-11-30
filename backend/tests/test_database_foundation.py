import asyncio
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient
import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import models
from app.core import database
from app.core.activity import (
    ActivityStatus,
    calculate_status,
    event_activity_intervals,
    interval_seconds,
)
from app.core.config import Settings
from app.core.database import get_db
from app.core.database import create_database_engine
from app.main import app
from app.models import ActivityEvent, Agent, AgentSession, Alert, Organization, StatusRule, User
from app.models.agent_session import SessionStatus
from app.schemas.events import ActivityEventCreate, EventType
from app.schemas.status_rule import StatusRuleConfig


@pytest.fixture
def sqlite_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    models.Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


def test_models_register_tables_and_relationships():
    assert set(models.Base.metadata.tables) == {
        "organizations",
        "users",
        "agents",
        "agent_sessions",
        "activity_events",
        "status_rules",
        "alerts",
    }
    assert "users" in Organization.__mapper__.relationships
    assert "sessions" in User.__mapper__.relationships
    assert "activity_events" in AgentSession.__mapper__.relationships
    assert "status_rule" in Organization.__mapper__.relationships


def test_event_type_schema_accepts_supported_values_and_rejects_unknown():
    payload = {
        "organization_id": uuid4(),
        "user_id": uuid4(),
        "agent_id": uuid4(),
        "session_id": uuid4(),
        "event_type": "PROMPT_SENT",
        "occurred_at": datetime.now(timezone.utc),
        "metadata": {"model": "example-model", "duration_ms": 1250},
    }
    event = ActivityEventCreate.model_validate(payload)
    assert event.event_type is EventType.PROMPT_SENT
    assert event.metadata["duration_ms"] == 1250

    with pytest.raises(ValidationError):
        ActivityEventCreate.model_validate({**payload, "event_type": "UNSUPPORTED"})
    with pytest.raises(ValidationError):
        ActivityEventCreate.model_validate(
            {**payload, "occurred_at": datetime(2026, 1, 1)}
        )
    with pytest.raises(ValidationError):
        ActivityEventCreate.model_validate(
            {**payload, "metadata": {"nested": {"prompt": "not persisted"}}}
        )


def test_status_rule_thresholds_validate_order():
    assert StatusRuleConfig().model_dump() == {
        "active_threshold_minutes": 1,
        "recent_idle_threshold_minutes": 2,
        "long_idle_alert_minutes": 3,
    }
    with pytest.raises(ValidationError):
        StatusRuleConfig(
            active_threshold_minutes=15,
            recent_idle_threshold_minutes=15,
            long_idle_alert_minutes=45,
        )
    with pytest.raises(ValidationError):
        StatusRuleConfig(
            active_threshold_minutes=5,
            recent_idle_threshold_minutes=15,
            long_idle_alert_minutes=15,
        )


def test_activity_status_transitions_and_processing_override():
    now = datetime.now(timezone.utc)
    thresholds = StatusRuleConfig()
    assert calculate_status(now, now, thresholds) is ActivityStatus.GREEN
    assert calculate_status(
        now - timedelta(seconds=61), now, thresholds
    ) is ActivityStatus.ORANGE
    assert calculate_status(
        now - timedelta(seconds=121), now, thresholds
    ) is ActivityStatus.RED
    assert calculate_status(
        now - timedelta(minutes=10), now, thresholds, is_processing=True
    ) is ActivityStatus.GREEN


def test_activity_windows_cap_idle_gaps_and_merge_overlapping_events():
    start = datetime(2026, 11, 30, 9, tzinfo=timezone.utc)
    intervals = event_activity_intervals(
        [
            (start, None),
            (start + timedelta(minutes=4), None),
            (start + timedelta(minutes=30), start + timedelta(minutes=33)),
        ],
        activity_window_minutes=5,
        range_start=start,
        range_end=start + timedelta(hours=1),
    )
    assert len(intervals) == 2
    assert interval_seconds(intervals) == 12 * 60


def test_database_settings_require_postgresql_and_load_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg2://db.example.invalid/agentpulse")
    configured = Settings(_env_file=None)
    assert configured.database_url == "postgresql+psycopg2://db.example.invalid/agentpulse"

    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url="sqlite:///not_allowed.db")
    monkeypatch.delenv("DATABASE_URL")
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        Settings(_env_file=None).require_database_url()


def test_generic_postgresql_url_uses_installed_psycopg2_driver():
    engine = create_database_engine(
        "postgresql://demo:sample$pass@db.example.invalid:5432/agentpulse?sslmode=require"
    )
    assert engine is not None
    assert engine.url.drivername == "postgresql+psycopg2"
    assert engine.url.query["sslmode"] == "require"
    engine.dispose()


def test_database_check_returns_false_without_engine(monkeypatch):
    monkeypatch.setattr(database, "engine", None)
    assert database.check_database_connection() is False


def test_database_check_suppresses_database_errors(monkeypatch):
    class UnavailableEngine:
        def connect(self):
            raise SQLAlchemyError("connection details must not escape")

    monkeypatch.setattr(database, "engine", UnavailableEngine())
    assert database.check_database_connection() is False


def test_get_db_maps_database_errors_to_service_unavailable(monkeypatch):
    class UnavailableSession:
        rolled_back = False
        closed = False

        def rollback(self):
            self.rolled_back = True

        def close(self):
            self.closed = True

    session = UnavailableSession()
    monkeypatch.setattr(database, "SessionLocal", lambda: session)
    dependency = database.get_db()
    assert next(dependency) is session

    with pytest.raises(HTTPException) as error:
        dependency.throw(SQLAlchemyError("connection details must not escape"))

    assert error.value.status_code == 503
    assert error.value.detail == "Database is unavailable."
    assert session.rolled_back is True
    assert session.closed is True


def test_health_reports_database_state_without_internal_details(monkeypatch):
    async def verify_routes():
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            root = await client.get("/")
            assert root.status_code == 200
            assert root.json() == {"service": "AgentPulse API", "status": "running"}

            docs = await client.get("/docs")
            assert docs.status_code == 200

            monkeypatch.setattr("app.api.routes.check_database_connection", lambda: False)
            response = await client.get("/health")
            assert response.status_code == 503
            assert response.json() == {"status": "degraded", "database": "unavailable"}
            assert "DATABASE_URL" not in response.text

            monkeypatch.setattr(database, "SessionLocal", None)
            unavailable = await client.get("/api/dashboard/overview")
            assert unavailable.status_code == 503
            assert "Database is not configured." in unavailable.text

            monkeypatch.setattr("app.api.routes.check_database_connection", lambda: True)
            response = await client.get("/health")
            assert response.status_code == 200
            assert response.json() == {"status": "healthy", "database": "connected"}

    asyncio.run(verify_routes())


def test_relational_constraints_preserve_history_and_enforce_org_email(sqlite_engine):
    organization = Organization(name="Test Org")
    second_organization = Organization(name="Second Org")
    with Session(sqlite_engine) as session:
        session.add_all([organization, second_organization])
        session.flush()
        user = User(
            organization_id=organization.id,
            name="Taylor Example",
            email="taylor@example.com",
        )
        session.add(user)
        session.flush()
        session.add(
            User(
                organization_id=second_organization.id,
                name="Taylor Example",
                email="taylor@example.com",
            )
        )
        session.commit()

        session.add(
            User(
                organization_id=organization.id,
                name="Duplicate Email",
                email="taylor@example.com",
            )
        )
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()

        agent = Agent(organization_id=organization.id, name="Test Agent")
        session.add(agent)
        session.flush()
        agent_session = AgentSession(
            organization_id=organization.id,
            user_id=user.id,
            agent_id=agent.id,
            started_at=datetime.now(timezone.utc),
            last_activity_at=datetime.now(timezone.utc),
            status=SessionStatus.ACTIVE,
        )
        session.add(agent_session)
        session.flush()
        session.add(
            ActivityEvent(
                organization_id=organization.id,
                user_id=user.id,
                agent_id=agent.id,
                session_id=agent_session.id,
                event_type=EventType.SESSION_STARTED,
                occurred_at=datetime.now(timezone.utc),
                event_metadata={},
            )
        )
        session.commit()

        session.delete(user)
        with pytest.raises(IntegrityError):
            session.commit()

    assert StatusRule.__table__.constraints


def test_seed_data_is_idempotent(sqlite_engine, monkeypatch, capsys):
    from app import seed

    monkeypatch.setattr(
        seed,
        "SessionLocal",
        sessionmaker(bind=sqlite_engine, autoflush=False, expire_on_commit=False),
    )

    seed.seed_development_data()
    with Session(sqlite_engine) as session:
        counts_before = (
            session.scalar(select(func.count()).select_from(AgentSession)),
            session.scalar(select(func.count()).select_from(ActivityEvent)),
            session.scalar(select(func.count()).select_from(Alert)),
        )
        assert counts_before[0] > 0
        assert counts_before[1] > 0
    seed.seed_development_data()

    with Session(sqlite_engine) as session:
        assert session.query(Organization).count() == 1
        assert session.query(User).count() == 4
        assert session.query(Agent).count() == 3
        assert session.query(StatusRule).count() == 1
        counts_after = (
            session.scalar(select(func.count()).select_from(AgentSession)),
            session.scalar(select(func.count()).select_from(ActivityEvent)),
            session.scalar(select(func.count()).select_from(Alert)),
        )
        assert counts_after == counts_before
    assert (
        capsys.readouterr().out.count(
            "Development seed data and seven days of sample activity are present."
        )
        == 2
    )


def test_demo_agent_persists_events_and_updates_dashboard(sqlite_engine, monkeypatch):
    from app import seed

    session_factory = sessionmaker(bind=sqlite_engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(seed, "SessionLocal", session_factory)
    seed.seed_development_data()

    def override_get_db():
        with session_factory() as session:
            yield session

    previous_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db

    try:
        with Session(sqlite_engine) as session:
            employee = session.scalar(
                select(User).where(User.email == "emma.wilson@example.com")
            )
            other_employee = session.scalar(
                select(User).where(User.email == "james.carter@example.com")
            )
            agent = session.scalar(
                select(Agent).where(Agent.name == "Research Agent")
            )
            assert employee is not None
            assert other_employee is not None
            assert agent is not None
            employee_id = str(employee.id)
            other_employee_id = str(other_employee.id)
            organization_id = str(employee.organization_id)
            agent_id = str(agent.id)

        async def verify_workflow():
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test",
            ) as client:
                before = await client.get("/api/dashboard/overview")
                assert before.status_code == 200
                before_employee = next(
                    item for item in before.json()["team"] if item["id"] == employee_id
                )
                assert before_employee["status"] == "red"

                started = await client.post(
                    "/api/sessions/start",
                    json={"user_id": other_employee_id, "agent_id": agent_id},
                )
                assert started.status_code == 200
                assert started.json()["created"] is True
                invalid_message = await client.post(
                    "/api/demo-agent/message",
                    json={
                        "user_id": employee_id,
                        "agent_id": agent_id,
                        "message": "   ",
                    },
                )
                assert invalid_message.status_code == 422

                event_response = await client.post(
                    "/api/events",
                    json={
                        "organization_id": organization_id,
                        "user_id": other_employee_id,
                        "agent_id": agent_id,
                        "session_id": started.json()["id"],
                        "event_type": "USER_FOLLOWUP",
                        "occurred_at": datetime.now(timezone.utc).isoformat(),
                        "metadata": {"source": "test"},
                    },
                )
                assert event_response.status_code == 201
                private_metadata = await client.post(
                    "/api/events",
                    json={
                        "organization_id": organization_id,
                        "user_id": other_employee_id,
                        "agent_id": agent_id,
                        "session_id": started.json()["id"],
                        "event_type": "PROMPT_SENT",
                        "occurred_at": datetime.now(timezone.utc).isoformat(),
                        "metadata": {"prompt": "must not be persisted"},
                    },
                )
                assert private_metadata.status_code == 422

                interaction = await client.post(
                    "/api/demo-agent/message",
                    json={
                        "user_id": employee_id,
                        "agent_id": agent_id,
                        "message": "Summarize confidential customer feedback.",
                    },
                )
                assert interaction.status_code == 200
                assert interaction.json()["activity_status"] == "green"

                after = await client.get("/api/dashboard/overview")
                after_employee = next(
                    item for item in after.json()["team"] if item["id"] == employee_id
                )
                assert after_employee["status"] == "green"

                details = await client.get(f"/api/users/{employee_id}/activity")
                assert details.status_code == 200
                event_types = {item["event_type"] for item in details.json()["events"]}
                assert {
                    "PROMPT_SENT",
                    "AGENT_STARTED",
                    "AGENT_RESPONSE",
                    "AGENT_COMPLETED",
                } <= event_types
                assert "confidential customer feedback" not in details.text

                for endpoint in (
                    "/api/users",
                    "/api/agents",
                    "/api/analytics/daily",
                    "/api/analytics/weekly",
                    "/api/alerts",
                ):
                    response = await client.get(endpoint)
                    assert response.status_code == 200, endpoint

        asyncio.run(verify_workflow())
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override

    with Session(sqlite_engine) as session:
        stored_events = list(
            session.scalars(
                select(ActivityEvent).where(ActivityEvent.user_id == UUID(employee_id))
            )
        )
        assert any(item.event_type is EventType.AGENT_COMPLETED for item in stored_events)
        assert all("confidential" not in str(item.event_metadata).casefold() for item in stored_events)
