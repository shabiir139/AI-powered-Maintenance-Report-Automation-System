import { useState } from "react";
import type { EquipmentInsight, RecurringCluster } from "../types/maintenance";
import { RecurringTable } from "../components/RecurringTable";
import { FailureModeTag, SeverityBadge } from "../components/StatusBadge";

interface RecurringIssuesPageProps {
  clusters: RecurringCluster[];
  allClusters: RecurringCluster[];
  equipment: EquipmentInsight[];
}

export function RecurringIssuesPage({
  clusters,
  allClusters,
  equipment,
}: RecurringIssuesPageProps) {
  const [showIsolated, setShowIsolated] = useState(false);
  const displayed = showIsolated ? allClusters : clusters;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            ML-Detected Recurring Equipment Problems
          </h2>
          <p className="text-xs text-slate-500">
            Issues clustered via TF-IDF n-grams and average-linkage agglomerative clustering
          </p>
        </div>
        <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700 cursor-pointer">
          <input
            type="checkbox"
            checked={showIsolated}
            onChange={(e) => setShowIsolated(e.target.checked)}
            className="rounded border-slate-300 text-brand-600 focus:ring-brand-500"
          />
          Include isolated (1x) findings
        </label>
      </div>

      <RecurringTable clusters={displayed} expanded />

      {equipment.length > 0 ? (
        <div className="card p-5">
          <h3 className="text-sm font-semibold text-slate-900 mb-3">
            Equipment Reliability Scorecard
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-2.5 pr-4 font-medium">Asset</th>
                  <th className="py-2.5 px-3 font-medium">Top Failure Mode</th>
                  <th className="py-2.5 px-3 font-medium">Peak Severity</th>
                  <th className="py-2.5 px-3 font-medium text-right">Issues</th>
                  <th className="py-2.5 px-3 font-medium text-right">Recurring</th>
                  <th className="py-2.5 px-3 font-medium text-right">Downtime</th>
                  <th className="py-2.5 pl-3 font-medium text-right">Est. Cost</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {equipment.map((eq) => (
                  <tr key={eq.equipment_id} className="hover:bg-slate-50/70">
                    <td className="py-3 pr-4">
                      <span className="font-mono text-xs font-semibold bg-slate-900 text-white px-2 py-0.5 rounded mr-2">
                        {eq.equipment_id}
                      </span>
                      <span className="text-slate-700">{eq.equipment_name}</span>
                    </td>
                    <td className="py-3 px-3">
                      <FailureModeTag mode={eq.top_failure_mode} />
                    </td>
                    <td className="py-3 px-3">
                      <SeverityBadge severity={eq.max_severity} />
                    </td>
                    <td className="py-3 px-3 text-right font-medium">{eq.issue_count}</td>
                    <td className="py-3 px-3 text-right text-amber-700 font-medium">
                      {eq.recurring_issue_count}
                    </td>
                    <td className="py-3 px-3 text-right text-rose-600 font-medium">
                      {eq.total_downtime_hours.toFixed(1)}h
                    </td>
                    <td className="py-3 pl-3 text-right font-medium text-slate-900">
                      ${Math.round(eq.estimated_cost_usd).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </div>
  );
}
