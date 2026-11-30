export function StatCard({
  label,
  value,
  detail,
  icon,
  accent = "blue",
}: {
  label: string;
  value: string | number;
  detail: string;
  icon: string;
  accent?: "blue" | "green" | "orange" | "red";
}) {
  const accents = {
    blue: "bg-blue-50 text-blue-700",
    green: "bg-emerald-50 text-emerald-700",
    orange: "bg-amber-50 text-amber-700",
    red: "bg-rose-50 text-rose-700",
  };

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm shadow-slate-900/[0.02]">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold tracking-wide text-slate-500">{label}</p>
          <p className="mt-3 text-2xl font-semibold tracking-tight text-slate-900">{value}</p>
          <p className="mt-1 text-xs text-slate-500">{detail}</p>
        </div>
        <span className={`flex size-9 items-center justify-center rounded-lg text-sm font-semibold ${accents[accent]}`}>
          {icon}
        </span>
      </div>
    </section>
  );
}
