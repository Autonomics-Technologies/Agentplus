"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { PageHeading } from "@/components/page-heading";
import { StatCard } from "@/components/stat-card";
import { TeamTable } from "@/components/team-table";
import { api, formatDuration, type DashboardOverview } from "@/lib/api";

export default function OverviewPage() {
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [error, setError] = useState("");

  const loadOverview = useCallback(async () => {
    try {
      const overview = await api.overview();
      setData(overview);
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The overview could not be loaded.");
    }
  }, []);

  useEffect(() => {
    const initial = window.setTimeout(() => void loadOverview(), 0);
    const timer = window.setInterval(() => void loadOverview(), 15_000);
    return () => {
      window.clearTimeout(initial);
      window.clearInterval(timer);
    };
  }, [loadOverview]);

  return (
    <>
      <PageHeading
        title="Agent Usage Overview"
        description="Monitor team activity, agent sessions and usage patterns."
        action={
          <Link
            className="inline-flex items-center justify-center rounded-lg bg-[#123b5d] px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-[#0f314d]"
            href="/demo-agent"
          >
            Simulate agent activity <span className="ml-2">↗</span>
          </Link>
        }
      />
      {error ? (
        <ErrorState message={error} onRetry={() => void loadOverview()} />
      ) : !data ? (
        <LoadingState label="Loading team activity…" />
      ) : (
        <>
          <div className="mb-6 grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
            <StatCard label="TEAM MEMBERS" value={data.summary.team_members} detail="Active in this workspace" icon="◉" />
            <StatCard label="ACTIVE NOW" value={data.summary.active_now} detail="Based on recent agent events" icon="↗" accent="green" />
            <StatCard label="ACTIVE HOURS TODAY" value={formatDuration(data.summary.active_seconds_today)} detail="Estimated from event windows" icon="◷" />
            <StatCard label="SESSIONS TODAY" value={data.summary.sessions_today} detail="Agent sessions started today" icon="▤" />
            <StatCard label="LONG IDLE" value={data.summary.long_idle} detail="Past configured alert threshold" icon="!" accent={data.summary.long_idle ? "red" : "blue"} />
          </div>

          <section className="rounded-xl border border-slate-200 bg-white shadow-sm shadow-slate-900/[0.02]">
            <div className="flex flex-col justify-between gap-3 border-b border-slate-100 px-5 py-4 sm:flex-row sm:items-center">
              <div>
                <h2 className="text-sm font-semibold text-slate-900">Live team status</h2>
                <p className="mt-0.5 text-xs text-slate-500">Current state is derived from each employee&apos;s latest activity.</p>
              </div>
              <Link href="/team" className="text-xs font-semibold text-blue-700 hover:text-blue-900">
                View team activity <span aria-hidden="true">→</span>
              </Link>
            </div>
            {data.team.length === 0 ? (
              <div className="p-5">
                <EmptyState title="No team activity yet" detail="Seed the demo workspace to populate employee and agent activity." />
              </div>
            ) : (
              <TeamTable employees={data.team} />
            )}
          </section>
          <p className="mt-4 text-xs leading-5 text-slate-500">
            Activity windows estimate engaged time from agent events; they are not a measure of employee productivity.
          </p>
        </>
      )}
    </>
  );
}
