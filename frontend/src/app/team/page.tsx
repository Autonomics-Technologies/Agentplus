"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { PageHeading } from "@/components/page-heading";
import { TeamTable } from "@/components/team-table";
import { api, type DashboardOverview } from "@/lib/api";

export default function TeamPage() {
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setData(await api.overview());
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Team activity could not be loaded.");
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

  const employees = useMemo(
    () =>
      (data?.team ?? []).filter((employee) =>
        `${employee.name} ${employee.role ?? ""} ${employee.current_agent ?? ""}`
          .toLowerCase()
          .includes(query.toLowerCase()),
      ),
    [data, query],
  );

  return (
    <>
      <PageHeading
        title="Team activity"
        description="A live view of employee sessions and recent agent usage."
      />
      {error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : !data ? (
        <LoadingState />
      ) : data.team.length === 0 ? (
        <EmptyState title="No team members found" detail="Seed the demo workspace to view its sample team." />
      ) : (
        <section className="rounded-xl border border-slate-200 bg-white">
          <div className="flex flex-col justify-between gap-3 border-b border-slate-100 p-4 sm:flex-row sm:items-center sm:px-5">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">Team members</h2>
              <p className="mt-1 text-xs text-slate-500">{employees.length} employees in view</p>
            </div>
            <label className="relative block w-full sm:max-w-xs">
              <span className="sr-only">Filter team members</span>
              <span className="absolute left-3 top-2.5 text-sm text-slate-400">⌕</span>
              <input
                className="w-full rounded-lg border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm outline-none placeholder:text-slate-400 focus:border-blue-400 focus:ring-2 focus:ring-blue-100"
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search employees or agents"
                value={query}
              />
            </label>
          </div>
          {employees.length ? (
            <TeamTable employees={employees} />
          ) : (
            <div className="p-5">
              <EmptyState title="No matches" detail="Try another employee, role, or agent name." />
            </div>
          )}
        </section>
      )}
    </>
  );
}
