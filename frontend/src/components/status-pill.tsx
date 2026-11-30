import type { ActivityStatus } from "@/lib/api";

const labels: Record<ActivityStatus, string> = {
  green: "Active",
  orange: "Recently idle",
  red: "Idle",
};

const colors: Record<ActivityStatus, string> = {
  green: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  orange: "bg-amber-50 text-amber-700 ring-amber-200",
  red: "bg-rose-50 text-rose-700 ring-rose-200",
};

export function StatusPill({ status }: { status: ActivityStatus }) {
  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full px-2.5 py-1 text-xs font-medium ring-1 ring-inset ${colors[status]}`}
    >
      <span className="size-1.5 rounded-full bg-current" />
      {labels[status]}
    </span>
  );
}
