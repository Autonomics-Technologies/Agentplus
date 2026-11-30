"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { PageHeading } from "@/components/page-heading";
import { StatCard } from "@/components/stat-card";
import { api, formatDuration, relativeTime, type AgentSummary } from "@/lib/api";

const agentMarks = ["R", "D", "S"];

export default function AgentsPage() {
  const [agents, setAgents] = useState<AgentSummary[] | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setAgents(await api.agents());
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Agents could not be loaded.");
    }
  }, []);

  useEffect(() => {
    const initial = window.setTimeout(() => void load(), 0);
    const timer = window.setInterval(() => void load(), 15_000);
    return () => {
      window.clearTimeout(initial);
      window.clearInterval(timer);
    };
  }, [load]);

  return (
    <>
      <PageHeading
        title="Agent activity"
        description="Understand which agents are being used and how sessions are progressing."
      />
      {error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : !agents ? (
        <LoadingState />
      ) : agents.length === 0 ? (
        <EmptyState title="No agents available" detail="Seed the demo workspace to view its agents." />
      ) : (
        <>
          <div className="mb-6 grid gap-3 sm:grid-cols-3">
            <StatCard label="AVAILABLE AGENTS" value={agents.length} detail="Configured in this workspace" icon="◇" />
            <StatCard label="ACTIVE SESSIONS" value={agents.reduce((sum, item) => sum + item.active_sessions, 0)} detail="Employees active right now" icon="↗" accent="green" />
            <StatCard label="SESSIONS TODAY" value={agents.reduce((sum, item) => sum + item.sessions_today, 0)} detail="Across all agents" icon="▤" />
          </div>
          <div className="grid gap-4 lg:grid-cols-2 xl:grid-cols-3">
            {agents.map((agent, index) => (
              <article className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm shadow-slate-900/[0.02]" key={agent.id}>
                <div className="flex items-start gap-3">
                  <span className="flex size-11 items-center justify-center rounded-xl bg-[#edf4f8] text-sm font-bold text-[#275b7b]">
                    {agentMarks[index % agentMarks.length]}
                  </span>
                  <div className="min-w-0 flex-1">
                    <h2 className="text-sm font-semibold text-slate-900">{agent.name}</h2>
                    <p className="mt-1 min-h-10 text-xs leading-5 text-slate-500">{agent.description ?? "AI agent"}</p>
                  </div>
                  <span className="rounded-full bg-emerald-50 px-2 py-1 text-[10px] font-semibold text-emerald-700">Available</span>
                </div>
                <div className="my-5 grid grid-cols-2 gap-3 border-y border-slate-100 py-4">
                  <div><p className="text-[11px] text-slate-500">Users today</p><p className="mt-1 text-base font-semibold text-slate-800">{agent.users_today}</p></div>
                  <div><p className="text-[11px] text-slate-500">Active sessions</p><p className="mt-1 text-base font-semibold text-slate-800">{agent.active_sessions}</p></div>
                  <div><p className="text-[11px] text-slate-500">Usage today</p><p className="mt-1 text-base font-semibold text-slate-800">{formatDuration(agent.usage_seconds_today)}</p></div>
                  <div><p className="text-[11px] text-slate-500">Sessions today</p><p className="mt-1 text-base font-semibold text-slate-800">{agent.sessions_today}</p></div>
                </div>
                <div className="flex items-center justify-between">
                  <p className="text-xs text-slate-500">Last activity {relativeTime(agent.last_activity_at)}</p>
                  <Link className="text-xs font-semibold text-blue-700 hover:text-blue-900" href="/demo-agent">
                    Try agent →
                  </Link>
                </div>
              </article>
            ))}
          </div>
        </>
      )}
    </>
  );
}
