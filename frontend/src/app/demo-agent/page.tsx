"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";

import { EmptyState, ErrorState, LoadingState } from "@/components/data-state";
import { PageHeading } from "@/components/page-heading";
import {
  api,
  type AgentOption,
  type DemoMessageResult,
  type EmployeeOption,
} from "@/lib/api";

const suggestedPrompts = [
  "Summarize customer feedback trends from this week.",
  "Draft a concise research brief about our latest market.",
];

export default function DemoAgentPage() {
  const [users, setUsers] = useState<EmployeeOption[] | null>(null);
  const [agents, setAgents] = useState<AgentOption[] | null>(null);
  const [userId, setUserId] = useState("");
  const [agentId, setAgentId] = useState("");
  const [message, setMessage] = useState("");
  const [result, setResult] = useState<DemoMessageResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [loadingData, setLoadingData] = useState(true);

  const loadOptions = useCallback(async () => {
    setLoadingData(true);
    try {
      const [employeeOptions, agentOptions] = await Promise.all([api.users(), api.agentOptions()]);
      setUsers(employeeOptions);
      setAgents(agentOptions);
      setUserId((current) =>
        current || employeeOptions.find((item) => item.name === "Emma Wilson")?.id || employeeOptions[0]?.id || "",
      );
      setAgentId((current) =>
        current || agentOptions.find((item) => item.name === "Research Agent")?.id || agentOptions[0]?.id || "",
      );
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Demo employees and agents could not be loaded.");
    } finally {
      setLoadingData(false);
    }
  }, []);

  useEffect(() => {
    const initial = window.setTimeout(() => void loadOptions(), 0);
    return () => window.clearTimeout(initial);
  }, [loadOptions]);

  const selectedUser = useMemo(() => users?.find((item) => item.id === userId), [users, userId]);
  const selectedAgent = useMemo(() => agents?.find((item) => item.id === agentId), [agents, agentId]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!userId || !agentId || !message.trim()) return;

    setLoading(true);
    setError("");
    setResult(null);
    try {
      const response = await api.sendDemoMessage({
        user_id: userId,
        agent_id: agentId,
        message: message.trim(),
      });
      setResult(response);
      setMessage("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The demo agent could not complete this request.");
    } finally {
      setLoading(false);
    }
  }

  if (loadingData) return <LoadingState label="Loading demo workspace…" />;
  if (error && (!users?.length || !agents?.length)) {
    return <ErrorState message={error} onRetry={() => void loadOptions()} />;
  }
  if (!users?.length || !agents?.length) {
    return <EmptyState title="Demo workspace is empty" detail="Seed the development workspace before trying the agent." />;
  }

  return (
    <>
      <PageHeading
        title="Try a demo agent"
        description="Send a test request and watch a real monitoring session and event trail appear."
      />
      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.3fr)_minmax(300px,0.7fr)]">
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm shadow-slate-900/[0.02]">
          <div className="flex items-center gap-3 border-b border-slate-100 px-5 py-4">
            <span className="flex size-10 items-center justify-center rounded-lg bg-[#edf4f8] text-sm font-bold text-[#275b7b]">AI</span>
            <div className="min-w-0">
              <h2 className="text-sm font-semibold text-slate-900">{selectedAgent?.name ?? "Agent"}</h2>
              <p className="text-xs text-slate-500">Simulation mode · no external LLM connected</p>
            </div>
            <span className="ml-auto rounded-full bg-blue-50 px-2.5 py-1 text-[10px] font-semibold text-blue-700">DEMO</span>
          </div>
          <div className="min-h-72 space-y-4 bg-[#fbfcfd] p-5 sm:p-7">
            {!result && !loading && (
              <div className="mx-auto max-w-lg py-10 text-center">
                <span className="mx-auto flex size-12 items-center justify-center rounded-xl border border-slate-200 bg-white text-lg text-[#285f80]">✳</span>
                <h3 className="mt-4 text-sm font-semibold text-slate-800">What would you like the agent to help with?</h3>
                <p className="mt-1 text-xs leading-5 text-slate-500">This demo returns a deterministic sample response while recording the usage workflow.</p>
              </div>
            )}
            {loading && (
              <div className="flex items-center gap-3 rounded-xl border border-blue-100 bg-white p-4">
                <span className="size-4 animate-spin rounded-full border-2 border-blue-100 border-t-blue-700" />
                <div><p className="text-sm font-medium text-slate-800">Agent is working…</p><p className="mt-0.5 text-xs text-slate-500">The active session and processing events have been recorded.</p></div>
              </div>
            )}
            {result && (
              <>
                <div className="ml-auto max-w-[85%] rounded-2xl rounded-tr-sm bg-[#eaf2f8] px-4 py-3 text-sm text-slate-700">
                  Request received and processed
                </div>
                <div className="max-w-[90%] rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-4 py-4">
                  <p className="text-[10px] font-bold uppercase tracking-wider text-[#285f80]">{selectedAgent?.name} · simulated response</p>
                  <p className="mt-2 text-sm leading-6 text-slate-700">{result.response}</p>
                </div>
                <div className="rounded-lg border border-emerald-100 bg-emerald-50 px-4 py-3 text-xs leading-5 text-emerald-800">
                  Monitoring recorded {result.event_count} event{result.event_count === 1 ? "" : "s"} in a persisted session. {selectedUser?.name} is now Active.
                  <Link className="ml-1 font-semibold underline underline-offset-2" href={`/employees/${userId}`}>View activity</Link>
                </div>
              </>
            )}
          </div>
          <form className="border-t border-slate-100 bg-white p-4 sm:p-5" onSubmit={submit}>
            <label className="sr-only" htmlFor="agent-message">Ask the agent</label>
            <textarea
              className="min-h-24 w-full resize-y rounded-lg border border-slate-200 px-3 py-3 text-sm outline-none placeholder:text-slate-400 focus:border-blue-400 focus:ring-2 focus:ring-blue-100"
              id="agent-message"
              maxLength={4000}
              onChange={(event) => setMessage(event.target.value)}
              placeholder="Ask the agent…"
              value={message}
            />
            <div className="mt-3 flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
              <div className="flex flex-wrap gap-2">
                <label className="sr-only" htmlFor="employee-select">Employee</label>
                <select className="max-w-[180px] rounded-md border border-slate-200 bg-white px-2.5 py-2 text-xs text-slate-700 outline-none focus:border-blue-400" id="employee-select" onChange={(event) => setUserId(event.target.value)} value={userId}>
                  {users.map((user) => <option key={user.id} value={user.id}>{user.name}</option>)}
                </select>
                <label className="sr-only" htmlFor="agent-select">Agent</label>
                <select className="max-w-[170px] rounded-md border border-slate-200 bg-white px-2.5 py-2 text-xs text-slate-700 outline-none focus:border-blue-400" id="agent-select" onChange={(event) => setAgentId(event.target.value)} value={agentId}>
                  {agents.map((agent) => <option key={agent.id} value={agent.id}>{agent.name}</option>)}
                </select>
              </div>
              <button
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#123b5d] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#0f314d] disabled:cursor-not-allowed disabled:opacity-50"
                disabled={loading || !message.trim()}
                type="submit"
              >
                {loading ? "Processing…" : "Send request"} <span aria-hidden="true">↑</span>
              </button>
            </div>
            {error && <p className="mt-3 rounded-md bg-rose-50 px-3 py-2 text-xs text-rose-800" role="alert">{error}</p>}
          </form>
        </section>

        <aside className="space-y-4">
          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <h2 className="text-sm font-semibold text-slate-900">Monitoring workflow</h2>
            <ol className="mt-4 space-y-4">
              {[
                ["01", "Session started or reused"],
                ["02", "Prompt event stored without message text"],
                ["03", "Agent processing and completion recorded"],
                ["04", "Team status recalculated from recent activity"],
              ].map(([step, title]) => (
                <li className="flex gap-3" key={step}>
                  <span className="flex size-7 shrink-0 items-center justify-center rounded-md bg-slate-100 text-[10px] font-bold text-slate-500">{step}</span>
                  <p className="pt-1 text-xs leading-5 text-slate-600">{title}</p>
                </li>
              ))}
            </ol>
          </section>
          <section className="rounded-xl border border-blue-100 bg-blue-50/60 p-5">
            <p className="text-xs font-semibold text-blue-900">Privacy by design</p>
            <p className="mt-2 text-xs leading-5 text-blue-800">
              Request text is used only in this page and is not stored. Monitoring records include event type, timing, agent and non-content metadata only.
            </p>
          </section>
          <section className="rounded-xl border border-slate-200 bg-white p-5">
            <p className="text-xs font-semibold text-slate-800">Try a sample request</p>
            <div className="mt-3 space-y-2">
              {suggestedPrompts.map((prompt) => (
                <button className="block w-full rounded-lg border border-slate-200 px-3 py-2 text-left text-xs leading-5 text-slate-600 hover:border-blue-200 hover:bg-blue-50/40" key={prompt} onClick={() => setMessage(prompt)} type="button">
                  {prompt}
                </button>
              ))}
            </div>
          </section>
        </aside>
      </div>
    </>
  );
}
