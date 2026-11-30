"use client";

import { useCallback, useEffect, useState } from "react";

import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { PageHeading } from "@/components/page-heading";
import { api, relativeTime, type AlertRecord } from "@/lib/api";

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<AlertRecord[] | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setAlerts(await api.alerts());
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Alerts could not be loaded.");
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

  const openCount = alerts?.filter((alert) => !alert.is_resolved).length ?? 0;

  return (
    <>
      <PageHeading
        title="Idle activity alerts"
        description="Long idle periods based on the configured agent activity threshold."
        action={
          alerts && (
            <span className="rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-600">
              {openCount} open
            </span>
          )
        }
      />
      {error ? (
        <ErrorState message={error} onRetry={() => void load()} />
      ) : !alerts ? (
        <LoadingState />
      ) : alerts.length === 0 ? (
        <EmptyState title="No idle alerts" detail="Long idle activity will appear here when the configured threshold is crossed." />
      ) : (
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-sm font-semibold text-slate-900">Recent alerts</h2>
            <p className="mt-1 text-xs text-slate-500">Includes seeded demonstration alerts and currently derived long-idle states.</p>
          </div>
          <div className="hidden overflow-x-auto md:block">
            <table className="w-full min-w-[690px] text-left">
              <thead className="bg-slate-50 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                <tr><th className="px-5 py-3.5">Employee</th><th className="px-4 py-3.5">Agent</th><th className="px-4 py-3.5">Alert</th><th className="px-4 py-3.5">Triggered</th><th className="px-4 py-3.5">Status</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {alerts.map((alert) => (
                  <tr className={alert.is_resolved ? "bg-slate-50/60" : ""} key={alert.id}>
                    <td className="px-5 py-4 text-sm font-medium text-slate-800">{alert.employee}</td>
                    <td className="px-4 py-4 text-sm text-slate-600">{alert.agent ?? "—"}</td>
                    <td className="px-4 py-4 text-sm text-slate-600">{alert.message}</td>
                    <td className="px-4 py-4 text-sm text-slate-500">{relativeTime(alert.triggered_at)}</td>
                    <td className="px-4 py-4">
                      <span className={`rounded-full px-2.5 py-1 text-[11px] font-medium ${alert.is_resolved ? "bg-slate-100 text-slate-600" : "bg-rose-50 text-rose-700"}`}>
                        {alert.is_resolved ? "Resolved" : "Open"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="divide-y divide-slate-100 md:hidden">
            {alerts.map((alert) => (
              <article className="p-4" key={alert.id}>
                <div className="flex items-start justify-between gap-3">
                  <div><p className="text-sm font-semibold text-slate-800">{alert.employee}</p><p className="mt-1 text-xs text-slate-500">{alert.agent ?? "Agent not specified"}</p></div>
                  <span className={`rounded-full px-2 py-1 text-[10px] font-medium ${alert.is_resolved ? "bg-slate-100 text-slate-600" : "bg-rose-50 text-rose-700"}`}>{alert.is_resolved ? "Resolved" : "Open"}</span>
                </div>
                <p className="mt-3 text-sm text-slate-700">{alert.message}</p>
                <p className="mt-2 text-xs text-slate-500">Triggered {relativeTime(alert.triggered_at)}</p>
              </article>
            ))}
          </div>
        </section>
      )}
    </>
  );
}
