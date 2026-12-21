import type { LucideIcon } from "lucide-react";

interface MetricCardProps {
  label: string;
  value: string | number;
  subtext?: string;
  icon: LucideIcon;
  tone?: "blue" | "rose" | "amber" | "emerald" | "slate";
}

const TONES = {
  blue: "bg-blue-50 text-blue-600",
  rose: "bg-rose-50 text-rose-600",
  amber: "bg-amber-50 text-amber-600",
  emerald: "bg-emerald-50 text-emerald-600",
  slate: "bg-slate-100 text-slate-600",
};

export function MetricCard({
  label,
  value,
  subtext,
  icon: Icon,
  tone = "blue",
}: MetricCardProps) {
  return (
    <div className="card p-5 flex items-start justify-between gap-4">
      <div className="min-w-0">
        <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
        <p className="mt-2 text-2xl font-semibold tracking-tight text-slate-900">{value}</p>
        {subtext ? <p className="mt-1 text-xs text-slate-500">{subtext}</p> : null}
      </div>
      <div className={`shrink-0 rounded-lg p-2.5 ${TONES[tone]}`}>
        <Icon className="h-5 w-5" />
      </div>
    </div>
  );
}
