# AgentPulse

AgentPulse is a portfolio demonstration of an AI-agent usage monitoring and analytics platform. It tracks agent session and event metadata to show team activity, estimate engaged time, summarize usage, and surface long-idle alerts.

This is a demo workspace with seeded sample employees and generated historical activity. It is not connected to or monitoring a real workforce.

## Stack and architecture

- **Frontend:** Next.js App Router, TypeScript, Tailwind CSS, Recharts
- **API:** FastAPI, Pydantic, SQLAlchemy 2.x
- **Database:** Supabase PostgreSQL
- **Schema changes:** Alembic

```text
agentpulse/
├── backend/
│   ├── app/
│   │   ├── api/v1/       # Dashboard, user, agent, analytics, session, alert APIs
│   │   ├── core/         # Settings, database, status and activity-window logic
│   │   ├── models/       # SQLAlchemy entities
│   │   ├── schemas/      # Validated API requests and status rules
│   │   ├── services/     # Activity aggregation and session recording
│   │   └── seed.py       # Idempotent demonstration data
│   ├── migrations/       # Alembic configuration and revisions
│   └── tests/
├── frontend/
│   └── src/
│       ├── app/          # Overview, team, employee, agent, analytics, alert, demo pages
│       ├── components/
│       └── lib/          # Typed API client and formatting helpers
└── docs/
```

## Configure the database

From `backend`, copy `.env.example` to `.env` and set `DATABASE_URL` to the PostgreSQL connection URL from Supabase. Never commit `.env` or paste database credentials into source files. Append `?sslmode=require` if required by the Supabase connection settings.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
# Set DATABASE_URL in backend/.env before running the commands below.
alembic upgrade head
python -m app.seed
```

The seed creates Demo Company, four sample employees, three agents, configurable demo thresholds, seven days of sample activity, and sample alerts. It is safe to run again and does not store prompts or responses.

## Run locally

Open two terminals from the project directory.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Set `NEXT_PUBLIC_API_URL` only if the API is not at `http://localhost:8000`.

### Backend

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

The API is at [http://localhost:8000](http://localhost:8000), with Swagger UI at [http://localhost:8000/docs](http://localhost:8000/docs).

## Demonstrate the workflow

1. Open **Overview** and review seeded team activity.
2. Select **Try demo agent** and choose an employee and agent.
3. Send a sample request. The API starts or reuses a session and writes the session, prompt-sent, agent-started, response, and completion events to PostgreSQL.
4. Return to **Overview** or **Team activity**. The employee status and activity/session counts refresh from persisted events.
5. Open that employee’s detail page to see the timeline, recent sessions, and content-free event history.
6. Explore **Agents**, **Analytics**, and **Alerts** for the seeded seven-day history and current derived long-idle states.

The demo response is deterministic and does not call an LLM provider.

## Activity and status model

Current employee status is derived at request time from event timestamps; it is not stored as session state. **Green** means Active, **Orange** means Recently Idle, and **Red** means Idle. Demo defaults are configurable with `ACTIVE_THRESHOLD_MINUTES=1`, `RECENT_IDLE_THRESHOLD_MINUTES=2`, and `LONG_IDLE_ALERT_MINUTES=3`. Agent-started, tool-called, or LLM-request events keep an open session green while execution is in progress. The status rule row is seeded with these values; changing the environment defaults and rerunning the seed updates the demo rule. Production-style thresholds such as 5/15/45 minutes can be configured later.

Active duration is an estimate, not the full elapsed span from the first to last event. Each event contributes a capped five-minute activity window, bounded by its session end and the requested reporting period. Overlapping windows are merged per employee before aggregation to avoid double-counting simultaneous event windows. Idle time is reported only inside recorded session spans.

## Privacy

AgentPulse records event types, timestamps, session and agent identifiers, and non-content metadata. It does not record prompts or model responses. The demo-agent message is used only to return its sample response and is not included in database event metadata. This demo does not perform screenshots, keylogging, browser-history collection, or other computer surveillance.

## API and tests

The UI uses:

- `GET /api/dashboard/overview`, `GET /api/users`, `GET /api/users/{id}/activity`
- `GET /api/agents`, `GET /api/analytics/daily`, `GET /api/analytics/weekly`
- `GET /api/alerts`
- `POST /api/sessions/start`, `POST /api/events`, `POST /api/demo-agent/message`

Run backend tests from `backend` with `pytest`. The focused workflow suite uses an isolated SQLite test database; application configuration and migrations are PostgreSQL-only. `/health` reports a generic `503` database-unavailable response when `DATABASE_URL` is missing or unreachable.

## Current limitations

This is a single-demo-workspace application with no authentication, external LLM integration, realtime subscriptions, or production alert delivery. Seeded activity is illustrative rather than real employee data. Live PostgreSQL migration, seeding, and app checks require a locally configured Supabase `DATABASE_URL`.
