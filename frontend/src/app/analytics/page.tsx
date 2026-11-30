"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { PageHeading } from "@/components/page-heading";
import { StatCard } from "@/components/stat-card";
import { api, formatDuration, type WeeklyAnalytics } from "@/lib/api";

const chartInk = "#285f80";
const quietInk = "#e6edf2";

function hours(seconds: number) {
  return Number((seconds / 3600).toFixed(1));
}

function hoursLabel(value: number) {
  return `${value.toFixed(1)}h`;
}

export default function AnalyticsPage() {
  const [data, setData] = useState<WeeklyAnalytics | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setData(await api.weeklyAnalytics());
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Analytics could not be loaded.");
    }
  }, []);

  useEffect(() => {
    const initial = window.setTimeout(() => void load(), 0);
    return () => window.clearTimeout(initial);
  }, [load]);

  const dailyData = useMemo(
    () =>
      (data?.days ?? []).map((day) => ({
        ...day,
        label: new Date(`${day.date}T12:00:00Z`).toLocaleDateString([], { weekday: "short" }),
        active_hours: hours(day.active_seconds),
      })),
    [data],
  );
  const employeeData = useMemo(
    () => (data?.employees ?? []).map((employee) => ({ ...employee, active_hours: hours(employee.active_seconds) })),
    [data],
  );
  const agentData = useMemo(
    () => (data?.agents ?? []).map((agent) => ({ ...agent, active_hours: hours(agent.active_seconds) })),
    [data],
  );
  const splitData = useMemo(
    () => [
      { name: "Active", value: data?.totals.active_seconds ?? 0 },
      { name: "Idle in sessions", value: data?.totals.idle_seconds ?? 0 },
    ],
    [data],
  );

  return (
    <>
      <PageHeading
        title="Usage analytics"
        description="A seven-day view of agent activity, session time and team usage."
      />
      {error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : !data ? (
        <LoadingState label="Loading usage analytics…" />
      ) : (
        <>
          <div className="mb-6 grid gap-3 sm:grid-cols-3">
            <StatCard label="ACTIVE HOURS" value={formatDuration(data.totals.active_seconds)} detail="Estimated event activity windows" icon="◷" />
            <StatCard label="TOTAL SESSIONS" value={data.totals.sessions} detail="Started in the previous seven days" icon="▤" />
            <StatCard label="AVERAGE SESSION" value={formatDuration(data.totals.sessions ? data.totals.active_seconds / data.totals.sessions : 0)} detail="Estimated active time per session" icon="◴" />
          </div>

          {!data.days.some((day) => day.active_seconds > 0) ? (
            <EmptyState title="No usage data yet" detail="Agent activity will be charted once events have been recorded." />
          ) : (
            <div className="grid gap-5 xl:grid-cols-2">
              <section className="rounded-xl border border-slate-200 bg-white p-5">
                <div className="mb-4"><h2 className="text-sm font-semibold text-slate-900">Weekly agent usage</h2><p className="mt-1 text-xs text-slate-500">Estimated active hours per day</p></div>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={dailyData} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
                      <CartesianGrid stroke="#edf1f4" strokeDasharray="3 3" vertical={false} />
                      <XAxis axisLine={false} dataKey="label" tickLine={false} tick={{ fill: "#64748b", fontSize: 11 }} />
                      <YAxis axisLine={false} tickLine={false} tick={{ fill: "#64748b", fontSize: 11 }} tickFormatter={hoursLabel} />
                      <Tooltip formatter={(value) => [hoursLabel(Number(value)), "Active"]} cursor={{ fill: "#f5f8fa" }} />
                      <Bar dataKey="active_hours" fill={chartInk} radius={[5, 5, 0, 0]} maxBarSize={44} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </section>

              <section className="rounded-xl border border-slate-200 bg-white p-5">
                <div className="mb-4"><h2 className="text-sm font-semibold text-slate-900">Usage by employee</h2><p className="mt-1 text-xs text-slate-500">Estimated active hours across the week</p></div>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={employeeData} layout="vertical" margin={{ top: 4, right: 22, bottom: 0, left: 10 }}>
                      <CartesianGrid stroke="#edf1f4" strokeDasharray="3 3" horizontal={false} />
                      <XAxis axisLine={false} type="number" tickLine={false} tick={{ fill: "#64748b", fontSize: 11 }} tickFormatter={hoursLabel} />
                      <YAxis axisLine={false} dataKey="name" type="category" tickLine={false} tick={{ fill: "#475569", fontSize: 11 }} width={108} />
                      <Tooltip formatter={(value) => [hoursLabel(Number(value)), "Active"]} cursor={{ fill: "#f5f8fa" }} />
                      <Bar dataKey="active_hours" fill={chartInk} radius={[0, 5, 5, 0]} maxBarSize={25} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </section>

              <section className="rounded-xl border border-slate-200 bg-white p-5">
                <div className="mb-4"><h2 className="text-sm font-semibold text-slate-900">Usage by agent</h2><p className="mt-1 text-xs text-slate-500">Estimated active hours by agent</p></div>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={agentData} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
                      <CartesianGrid stroke="#edf1f4" strokeDasharray="3 3" vertical={false} />
                      <XAxis axisLine={false} dataKey="name" tickLine={false} tick={{ fill: "#64748b", fontSize: 10 }} />
                      <YAxis axisLine={false} tickLine={false} tick={{ fill: "#64748b", fontSize: 11 }} tickFormatter={hoursLabel} />
                      <Tooltip formatter={(value) => [hoursLabel(Number(value)), "Active"]} cursor={{ fill: "#f5f8fa" }} />
                      <Bar dataKey="active_hours" fill="#43849c" radius={[5, 5, 0, 0]} maxBarSize={48} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </section>

              <section className="rounded-xl border border-slate-200 bg-white p-5">
                <div className="mb-4"><h2 className="text-sm font-semibold text-slate-900">Active vs idle in sessions</h2><p className="mt-1 text-xs text-slate-500">Idle time is measured only within recorded sessions</p></div>
                <div className="flex h-64 items-center justify-center">
                  <div className="h-56 w-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie data={splitData} dataKey="value" nameKey="name" innerRadius={66} outerRadius={88} paddingAngle={3} stroke="none">
                          <Cell fill={chartInk} />
                          <Cell fill={quietInk} />
                        </Pie>
                        <Tooltip formatter={(value) => [formatDuration(Number(value)), ""]} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="ml-5 space-y-3 text-xs">
                    {splitData.map((item, index) => (
                      <p className="flex items-center gap-2 text-slate-600" key={item.name}>
                        <span className="size-2 rounded-full" style={{ backgroundColor: index === 0 ? chartInk : quietInk }} />
                        <span>{item.name}<strong className="ml-2 text-slate-800">{formatDuration(item.value)}</strong></span>
                      </p>
                    ))}
                  </div>
                </div>
              </section>
            </div>
          )}
          <p className="mt-4 text-xs leading-5 text-slate-500">Activity is estimated from agent events with a capped five-minute activity window. It does not represent productivity or time spent at a computer.</p>
        </>
      )}
    </>
  );
}
