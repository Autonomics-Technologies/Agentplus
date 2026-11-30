export type ActivityStatus = "green" | "orange" | "red";

export interface EmployeeSummary {
  id: string;
  name: string;
  role: string | null;
  current_agent: string | null;
  status: ActivityStatus;
  active_seconds_today: number;
  sessions_today: number;
  last_activity_at: string | null;
}

export interface DashboardOverview {
  summary: {
    team_members: number;
    active_now: number;
    active_seconds_today: number;
    sessions_today: number;
    long_idle: number;
  };
  team: EmployeeSummary[];
}

export interface EmployeeOption {
  id: string;
  name: string;
  email: string;
  role: string | null;
}

export interface AgentOption {
  id: string;
  name: string;
  description: string | null;
}

export interface EmployeeActivity {
  user: {
    id: string;
    name: string;
    role: string | null;
    status: ActivityStatus;
    last_activity_at: string | null;
  };
  stats: {
    active_today_seconds: number;
    active_week_seconds: number;
    sessions_today: number;
    average_session_seconds: number;
  };
  timeline: { start: string; end: string }[];
  sessions: {
    id: string;
    agent_id: string;
    agent_name: string;
    started_at: string;
    ended_at: string | null;
    last_activity_at: string;
    duration_seconds: number;
    status: "active" | "completed";
  }[];
  events: {
    id: string;
    event_type: string;
    occurred_at: string;
    agent_name: string;
    metadata: Record<string, unknown>;
  }[];
}

export interface AgentSummary {
  id: string;
  name: string;
  description: string | null;
  users_today: number;
  active_sessions: number;
  usage_seconds_today: number;
  sessions_today: number;
  last_activity_at: string | null;
}

export interface WeeklyAnalytics {
  days: {
    date: string;
    active_seconds: number;
    idle_seconds: number;
    sessions: number;
  }[];
  employees: { id: string; name: string; active_seconds: number }[];
  agents: { id: string; name: string; active_seconds: number }[];
  totals: {
    active_seconds: number;
    idle_seconds: number;
    sessions: number;
  };
}

export interface AlertRecord {
  id: string;
  user_id: string;
  employee: string;
  agent: string | null;
  alert_type: string;
  message: string;
  triggered_at: string;
  is_resolved: boolean;
}

export interface DemoMessageResult {
  session_id: string;
  session_created: boolean;
  response: string;
  activity_status: ActivityStatus;
  event_count: number;
}

const apiBase = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(
  /\/$/,
  "",
);

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${apiBase}${path}`, {
      ...init,
      cache: "no-store",
      headers: {
        "Content-Type": "application/json",
        ...init?.headers,
      },
    });
  } catch {
    throw new Error("Unable to reach the AgentPulse API. Check that the backend is running.");
  }

  if (!response.ok) {
    let message = `Request failed (${response.status}).`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) message = body.detail;
    } catch {
      // Keep the generic HTTP error if the response isn't JSON.
    }
    throw new Error(message);
  }

  return (await response.json()) as T;
}

export const api = {
  overview: () => request<DashboardOverview>("/api/dashboard/overview"),
  users: () => request<EmployeeOption[]>("/api/users"),
  employeeActivity: (id: string) =>
    request<EmployeeActivity>(`/api/users/${encodeURIComponent(id)}/activity`),
  agents: () => request<AgentSummary[]>("/api/agents"),
  agentOptions: () => request<AgentOption[]>("/api/agents"),
  weeklyAnalytics: () => request<WeeklyAnalytics>("/api/analytics/weekly"),
  dailyAnalytics: () => request<{ date: string | null; active_seconds: number; idle_seconds: number; sessions: number }>(
    "/api/analytics/daily",
  ),
  alerts: () => request<AlertRecord[]>("/api/alerts"),
  sendDemoMessage: (input: {
    user_id: string;
    agent_id: string;
    message: string;
  }) =>
    request<DemoMessageResult>("/api/demo-agent/message", {
      method: "POST",
      body: JSON.stringify(input),
    }),
};

export function formatDuration(seconds: number): string {
  const totalMinutes = Math.floor(Math.max(0, seconds) / 60);
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  if (hours === 0) return `${minutes}m`;
  return `${hours}h ${String(minutes).padStart(2, "0")}m`;
}

export function relativeTime(value: string | null): string {
  if (!value) return "No activity";
  const minutes = Math.max(0, Math.floor((Date.now() - new Date(value).getTime()) / 60_000));
  if (minutes < 1) return "Now";
  if (minutes === 1) return "1m ago";
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  return `${Math.floor(hours / 24)}d ago`;
}
