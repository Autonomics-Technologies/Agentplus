"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { PageHeading } from "@/components/page-heading";
import { StatCard } from "@/components/stat-card";
import { StatusPill } from "@/components/status-pill";
import {
  api,
  formatDuration,
  relativeTime,
  type EmployeeActivity,
} from "@/lib/api";

function formatClock(value: string) {
  return new Date(value).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export default function EmployeeActivityPage() {
  const params = useParams<{ id: string }>();
  const [data, setData] = useState<EmployeeActivity | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setData(await api.employeeActivity(params.id));
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Employee activity could not be loaded.");
    }
  }, [params.id]);

  useEffect(() => {
    const initial = window.setTimeout(() => void load(), 0);
    const timer = window.setInterval(() => void load(), 15_000);
    return () => {
      window.clearTimeout(initial);
      window.clearInterval(timer);
    };
  }, [load]);

  if (error) return <ErrorState message={error} onRetry={() => void load()} />;
  if (!data) return <LoadingState label="Loading employee activity…" />;

  const today = new Date();
  const timelineStart = Date.UTC(
    today.getUTCFullYear(),
    today.getUTCMonth(),
    today.getUTCDate(),
  );
  const dayLength = 24 * 60 * 60 * 1000;

  return (
    <>
      <PageHeading
        title={data.user.name}
        description={data.user.role ?? "Team member"}
        action={
          <Link className="text-sm font-medium text-slate-600 hover:text-slate-900" href="/team">
            ← Back to team
          </Link>
        }
      />
      <div className="mb-5 flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white px-5 py-4">
        <StatusPill status={data.user.status} />
        <span className="text-sm text-slate-500">
          Last activity {relativeTime(data.user.last_activity_at)}
        </span>
        <Link className="ml-auto text-xs font-semibold text-blue-700 hover:text-blue-900" href="/demo-agent">
          Simulate agent interaction →
        </Link>
      </div>

      <div className="mb-6 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="ACTIVE TODAY" value={formatDuration(data.stats.active_today_seconds)} detail="Estimated event activity windows" icon="◷" />
        <StatCard label="ACTIVE THIS WEEK" value={formatDuration(data.stats.active_week_seconds)} detail="Previous seven days" icon="↗" />
        <StatCard label="SESSIONS TODAY" value={data.stats.sessions_today} detail="Sessions started today" icon="▤" />
        <StatCard label="AVERAGE SESSION" value={formatDuration(data.stats.average_session_seconds)} detail="Across recent sessions" icon="◴" />
      </div>

      <section className="mb-6 rounded-xl border border-slate-200 bg-white p-5">
        <div className="mb-5">
          <h2 className="text-sm font-semibold text-slate-900">Activity timeline</h2>
          <p className="mt-1 text-xs text-slate-500">Active windows are estimated from recorded agent events. Gaps remain idle time.</p>
        </div>
        <div className="relative h-12 rounded-lg bg-slate-100">
          {data.timeline.map((interval, index) => {
            const start = new Date(interval.start).getTime();
            const end = new Date(interval.end).getTime();
            const left = Math.max(0, ((start - timelineStart) / dayLength) * 100);
            const width = Math.max(0.35, ((end - start) / dayLength) * 100);
            return (
              <span
                aria-label={`Active from ${formatClock(interval.start)} to ${formatClock(interval.end)}`}
                className="absolute top-2 h-8 rounded-md bg-emerald-500"
                key={`${interval.start}-${index}`}
                style={{ left: `${left}%`, width: `${Math.min(width, 100 - left)}%` }}
                title={`${formatClock(interval.start)} – ${formatClock(interval.end)}`}
              />
            );
          })}
          {!data.timeline.length && (
            <span className="flex h-full items-center justify-center text-xs text-slate-500">
              No agent activity recorded today
            </span>
          )}
        </div>
        <div className="mt-2 flex justify-between text-[10px] text-slate-400">
          {["12 AM", "6 AM", "12 PM", "6 PM", "12 AM"].map((tick) => <span key={tick}>{tick}</span>)}
        </div>
        <div className="mt-4 flex flex-wrap gap-4 text-xs text-slate-500">
          <span className="inline-flex items-center gap-2"><i className="size-2 rounded-full bg-emerald-500" />Agent activity window</span>
          <span className="inline-flex items-center gap-2"><i className="size-2 rounded-full bg-slate-200" />No recorded activity</span>
        </div>
      </section>

      <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-sm font-semibold text-slate-900">Recent sessions</h2>
          </div>
          {data.sessions.length === 0 ? (
            <div className="p-5"><EmptyState title="No sessions yet" detail="Agent sessions will appear here after an interaction." /></div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[560px] text-left text-sm">
                <thead className="bg-slate-50 text-[11px] uppercase tracking-wide text-slate-500">
                  <tr><th className="px-5 py-3">Agent</th><th className="px-4 py-3">Started</th><th className="px-4 py-3">Ended</th><th className="px-4 py-3">Duration</th><th className="px-4 py-3">Status</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.sessions.map((item) => (
                    <tr key={item.id}>
                      <td className="px-5 py-3 font-medium text-slate-800">{item.agent_name}</td>
                      <td className="px-4 py-3 text-slate-500">{formatClock(item.started_at)}</td>
                      <td className="px-4 py-3 text-slate-500">{item.ended_at ? formatClock(item.ended_at) : "In progress"}</td>
                      <td className="px-4 py-3 text-slate-600">{formatDuration(item.duration_seconds)}</td>
                      <td className="px-4 py-3"><span className="rounded-full bg-slate-100 px-2 py-1 text-[11px] capitalize text-slate-600">{item.status}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-sm font-semibold text-slate-900">Recent activity events</h2>
            <p className="mt-1 text-xs text-slate-500">Interaction metadata only; no prompts or responses.</p>
          </div>
          {data.events.length === 0 ? (
            <div className="p-5"><EmptyState title="No recent events" detail="Recorded agent interactions will appear here." /></div>
          ) : (
            <ol className="max-h-[390px] divide-y divide-slate-100 overflow-y-auto">
              {data.events.map((event) => (
                <li className="flex gap-3 px-5 py-3" key={event.id}>
                  <span className="mt-1.5 size-2 shrink-0 rounded-full bg-blue-500" />
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-slate-800">{event.event_type.replaceAll("_", " ")}</p>
                    <p className="mt-0.5 text-xs text-slate-500">{event.agent_name} · {formatClock(event.occurred_at)}</p>
                  </div>
                </li>
              ))}
            </ol>
          )}
        </section>
      </div>
    </>
  );
}
