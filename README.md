```markdown
# AgentPulse

**AI-agent activity monitoring and analytics demo**

AgentPulse is a portfolio project that demonstrates how organizations could understand AI-agent usage through event-based activity tracking, employee and agent sessions, analytics, and idle alerts.

> **Demo only:** Data is seeded and illustrative. AgentPulse is not connected to or monitoring a real workforce.

## What it demonstrates

- **Event-based activity tracking** using timestamps, event types, and non-content metadata.
- **Employee and agent sessions**, including session history and recent activity.
- **Status indicators:** Green = Active, Orange = Recently Idle, Red = Idle.
- **Daily and weekly analytics** with estimated activity duration.
- **Long-idle alerts** based on configurable thresholds.
- **Demo Agent** interactions that update session and activity records. Its response is simulated; no external LLM is called.

## Architecture

```text
Next.js web app
      │ Typed API requests
      ▼
FastAPI service
      │ SQLAlchemy
      ▼
Supabase PostgreSQL
```

Alembic manages database migrations. The backend contains the API, models, schemas, and services; the frontend contains the App Router pages and shared UI components.

## Technology

- **Frontend:** Next.js App Router, TypeScript, Tailwind CSS, Recharts
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy
- **Database:** Supabase PostgreSQL
- **Migrations:** Alembic

## Project structure

```text
agentpulse/
├── backend/
│   ├── app/
│   │   ├── api/v1/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── seed.py
│   ├── migrations/
│   └── tests/
├── frontend/
│   └── src/
│       ├── app/
│       ├── components/
│       └── lib/
├── docs/
├── .gitignore
└── README.md
```

## Run locally

### 1. Configure PostgreSQL

Create a Supabase PostgreSQL database, then configure the backend environment:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Set `DATABASE_URL` in `backend/.env` to your database connection URL. The example file contains placeholders only. **Do not commit `.env` or share its credentials.**

Apply the schema and create demo data:

```powershell
python -m alembic upgrade head
python -m app.seed
```

The seed is safe to rerun. It creates a demo organization, sample employees and agents, historical activity, and sample alerts.

### 2. Start the backend

From `backend`, with the virtual environment activated:

```powershell
uvicorn app.main:app --reload
```

The API runs at [http://localhost:8000](http://localhost:8000). Interactive API documentation is available at [http://localhost:8000/docs](http://localhost:8000/docs).

### 3. Start the frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). By default, the frontend connects to the API at `http://localhost:8000`.

## Try the demo

1. Open **Overview** or **Team Activity** to review seeded activity.
2. Select an employee and open **Demo Agent**.
3. Send a sample message and review the updated session and activity.
4. Explore **Agents**, **Analytics**, and **Alerts**.

The demo response is deterministic. The submitted message is not stored in activity-event metadata; events record activity types, timestamps, identifiers, and non-content metadata.

## Activity and analytics notes

Employee status is derived from recent event timestamps rather than stored as a status field. Thresholds and activity-window length can be configured through environment variables in `backend/.env`.

Activity duration is an estimate: each event contributes a capped activity window, overlapping windows are merged, and idle time is counted only within recorded session spans.

## Checks

Run backend tests:

```powershell
cd backend
pytest
```

Run frontend lint and production build:

```powershell
cd frontend
npm run lint
npm run build
```

## Limitations

AgentPulse is a single-workspace demonstration. It does not include authentication, external LLM integration, realtime subscriptions, or production alert delivery. Seeded activity is illustrative, and activity-duration metrics are estimates.
```
