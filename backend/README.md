# AgentPulse API

FastAPI service for the AgentPulse usage-monitoring demonstration.

## Setup

Create a virtual environment and install runtime plus test dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Set `DATABASE_URL` in `.env` to the Supabase PostgreSQL URL. Add `?sslmode=require` if required by the supplied connection settings. Do not commit `.env` or expose its value in logs or endpoint responses.

Status thresholds and the active-time window are configurable through `ACTIVE_THRESHOLD_MINUTES`, `RECENT_IDLE_THRESHOLD_MINUTES`, `LONG_IDLE_ALERT_MINUTES`, and `ACTIVITY_WINDOW_MINUTES`. Demo defaults are 1, 2, 3, and 5 minutes respectively.

## Migration and seed

Run from this directory after configuring the database:

```powershell
alembic upgrade head
python -m app.seed
```

The idempotent development seed creates the demonstration organization, users, agents, default status rule, seven days of generated sample activity, and sample long-idle alerts. It does not generate prompt or response content. Production schema changes should use Alembic; the API does not call `Base.metadata.create_all()`.

## Run and verify

```powershell
uvicorn app.main:app --reload
```

The API listens at `http://localhost:8000`. Open `/docs` for Swagger UI. `GET /health` checks database connectivity and returns only generic status information; it does not expose connection details.

## Endpoints

- `GET /api/dashboard/overview`
- `GET /api/users`
- `GET /api/users/{id}/activity`
- `GET /api/agents`
- `GET /api/analytics/daily`
- `GET /api/analytics/weekly`
- `GET /api/alerts`
- `POST /api/sessions/start`
- `POST /api/events`
- `POST /api/demo-agent/message`

The demo-agent endpoint records session and interaction events without storing the supplied message. The response is a fixed simulation and does not require an LLM API.

## Tests

```powershell
pytest
```

Tests use an isolated in-memory SQLite database to verify models and the API workflow. The application rejects non-PostgreSQL `DATABASE_URL` values; migrations and live Supabase connectivity still require a configured PostgreSQL URL.
