import Link from "next/link";

import { formatDuration, relativeTime, type EmployeeSummary } from "@/lib/api";
import { StatusPill } from "@/components/status-pill";

export function TeamTable({ employees }: { employees: EmployeeSummary[] }) {
  return (
    <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
      <div className="hidden overflow-x-auto md:block">
        <table className="w-full min-w-[760px] text-left">
          <thead className="border-b border-slate-200 bg-slate-50/80">
            <tr className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
              <th className="px-5 py-3.5">Employee</th>
              <th className="px-4 py-3.5">Current agent</th>
              <th className="px-4 py-3.5">Status</th>
              <th className="px-4 py-3.5">Active today</th>
              <th className="px-4 py-3.5">Sessions</th>
              <th className="px-4 py-3.5">Last activity</th>
              <th className="w-10 px-4 py-3.5" />
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {employees.map((employee) => (
              <tr className="group hover:bg-slate-50/70" key={employee.id}>
                <td className="px-5 py-4">
                  <Link href={`/employees/${employee.id}`} className="flex items-center gap-3">
                    <span className="flex size-9 items-center justify-center rounded-full bg-[#eaf2f8] text-xs font-semibold text-[#285c7d]">
                      {employee.name.split(" ").map((part) => part[0]).join("")}
                    </span>
                    <span>
                      <span className="block text-sm font-medium text-slate-800 group-hover:text-blue-700">
                        {employee.name}
                      </span>
                      <span className="block text-xs text-slate-500">{employee.role ?? "Team member"}</span>
                    </span>
                  </Link>
                </td>
                <td className="px-4 py-4 text-sm text-slate-600">{employee.current_agent ?? "—"}</td>
                <td className="px-4 py-4"><StatusPill status={employee.status} /></td>
                <td className="px-4 py-4 text-sm font-medium text-slate-700">{formatDuration(employee.active_seconds_today)}</td>
                <td className="px-4 py-4 text-sm text-slate-600">{employee.sessions_today}</td>
                <td className="px-4 py-4 text-sm text-slate-500">{relativeTime(employee.last_activity_at)}</td>
                <td className="px-4 py-4 text-slate-400"><Link href={`/employees/${employee.id}`} aria-label={`View ${employee.name}`}>›</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="divide-y divide-slate-100 md:hidden">
        {employees.map((employee) => (
          <Link
            className="block p-4 hover:bg-slate-50"
            href={`/employees/${employee.id}`}
            key={employee.id}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-sm font-semibold text-slate-800">{employee.name}</p>
                <p className="mt-0.5 text-xs text-slate-500">{employee.role ?? "Team member"}</p>
              </div>
              <StatusPill status={employee.status} />
            </div>
            <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
              <span>{employee.current_agent ?? "No current agent"}</span>
              <span>{formatDuration(employee.active_seconds_today)} active</span>
              <span>{employee.sessions_today} sessions</span>
              <span>{relativeTime(employee.last_activity_at)}</span>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
