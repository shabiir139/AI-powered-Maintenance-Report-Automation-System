import type { Severity } from "../types/maintenance";

const STYLES: Record<Severity, string> = {
  low: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  medium: "bg-amber-50 text-amber-700 ring-amber-600/20",
  high: "bg-orange-50 text-orange-700 ring-orange-600/20",
  critical: "bg-rose-50 text-rose-700 ring-rose-600/20",
};

export function SeverityBadge({ severity }: { severity: string }) {
  const key = (severity.toLowerCase() in STYLES ? severity.toLowerCase() : "medium") as Severity;
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ring-1 ring-inset ${STYLES[key]}`}
    >
      {key}
    </span>
  );
}

export function FailureModeTag({ mode }: { mode: string }) {
  return (
    <span className="inline-flex items-center rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
      {mode.replace(/_/g, " ")}
    </span>
  );
}
