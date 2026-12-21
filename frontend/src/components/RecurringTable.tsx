import { AlertTriangle, CheckCircle2, Clock } from "lucide-react";
import type { RecurringCluster } from "../types/maintenance";
import { FailureModeTag, SeverityBadge } from "./StatusBadge";

interface RecurringTableProps {
  clusters: RecurringCluster[];
  expanded?: boolean;
}

export function RecurringTable({ clusters, expanded = false }: RecurringTableProps) {
  if (!clusters.length) {
    return (
      <div className="card p-8 text-center text-sm text-slate-500">
        No recurring problem clusters detected yet. Upload multiple PDF maintenance reports to run
        automated similarity clustering.
      </div>
    );
  }

  if (expanded) {
    return (
      <div className="space-y-4">
        {clusters.map((cluster) => (
          <article key={cluster.id} className="card p-5 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="text-base font-semibold text-slate-900">{cluster.title}</h3>
                  <FailureModeTag mode={cluster.failure_mode} />
                  {cluster.is_recurring ? (
                    <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-medium text-rose-700 ring-1 ring-inset ring-rose-600/20">
                      <AlertTriangle className="h-3 w-3" />
                      Recurring ({cluster.occurrence_count}x)
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600">
                      Isolated (1x)
                    </span>
                  )}
                </div>
                <p className="mt-1.5 text-sm text-slate-600">{cluster.summary}</p>
              </div>
              <div className="flex items-center gap-4 text-xs text-slate-500 shrink-0">
                <div className="flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5" />
                  <span className="font-semibold text-slate-800">
                    {cluster.total_downtime_hours.toFixed(1)}h
                  </span>
                </div>
                <span>Similarity: {(cluster.avg_similarity * 100).toFixed(0)}%</span>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
              <div className="rounded-lg bg-slate-50 p-3 border border-slate-100">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Probable Root Cause
                </p>
                <p className="mt-1 text-slate-700">{cluster.root_cause_hypothesis}</p>
              </div>
              <div className="rounded-lg bg-emerald-50/70 p-3 border border-emerald-100">
                <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700 flex items-center gap-1">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Recommended Action
                </p>
                <p className="mt-1 text-emerald-900">{cluster.recommended_action}</p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="font-medium text-slate-500">Affected assets:</span>
              {cluster.affected_equipment.map((eq) => (
                <span
                  key={eq}
                  className="rounded bg-slate-900 px-2 py-0.5 font-mono text-slate-100"
                >
                  {eq}
                </span>
              ))}
              {cluster.top_keywords.length > 0 ? (
                <>
                  <span className="ml-2 font-medium text-slate-500">Terms:</span>
                  {cluster.top_keywords.slice(0, 5).map((kw) => (
                    <span
                      key={kw}
                      className="rounded-full bg-blue-50 px-2 py-0.5 text-blue-700"
                    >
                      {kw}
                    </span>
                  ))}
                </>
              ) : null}
            </div>

            {cluster.sample_issues.length > 0 ? (
              <div className="border-t border-slate-100 pt-3">
                <p className="text-xs font-medium text-slate-500 mb-2">Matched Incidents</p>
                <ul className="space-y-1.5">
                  {cluster.sample_issues.map((issue) => (
                    <li
                      key={issue.id}
                      className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-700 bg-slate-50/70 rounded px-3 py-1.5"
                    >
                      <span className="truncate">
                        <span className="font-mono font-semibold mr-2">{issue.equipment_id}</span>
                        {issue.issue_title}
                      </span>
                      <span className="flex items-center gap-2 shrink-0">
                        <SeverityBadge severity={issue.severity} />
                        <span className="text-slate-500">{issue.downtime_hours.toFixed(1)}h</span>
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
          </article>
        ))}
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm text-left">
        <thead className="text-xs uppercase text-slate-500 border-b border-slate-200">
          <tr>
            <th className="py-2.5 pr-4 font-medium">Recurring Problem</th>
            <th className="py-2.5 px-3 font-medium">Mode</th>
            <th className="py-2.5 px-3 font-medium">Assets</th>
            <th className="py-2.5 px-3 font-medium text-right">Events</th>
            <th className="py-2.5 pl-3 font-medium text-right">Downtime</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {clusters.slice(0, 5).map((cluster) => (
            <tr key={cluster.id} className="hover:bg-slate-50/80">
              <td className="py-3 pr-4">
                <p className="font-medium text-slate-900">{cluster.title}</p>
                <p className="text-xs text-slate-500 line-clamp-1">{cluster.recommended_action}</p>
              </td>
              <td className="py-3 px-3 whitespace-nowrap">
                <FailureModeTag mode={cluster.failure_mode} />
              </td>
              <td className="py-3 px-3 font-mono text-xs text-slate-600">
                {cluster.affected_equipment.slice(0, 3).join(", ")}
                {cluster.affected_equipment.length > 3
                  ? ` +${cluster.affected_equipment.length - 3}`
                  : ""}
              </td>
              <td className="py-3 px-3 text-right font-semibold text-slate-900">
                {cluster.occurrence_count}
              </td>
              <td className="py-3 pl-3 text-right font-medium text-rose-600">
                {cluster.total_downtime_hours.toFixed(1)}h
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
