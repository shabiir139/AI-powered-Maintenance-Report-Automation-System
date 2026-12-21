import { useState } from "react";
import { Activity, AlertTriangle, CheckCircle2, Loader2, Play, ShieldCheck } from "lucide-react";
import type { MLPipelineRun } from "../types/maintenance";
import { MetricCard } from "../components/MetricCard";

interface MLPipelinePageProps {
  runs: MLPipelineRun[];
  onRetrain: () => Promise<void>;
}

export function MLPipelinePage({ runs, onRetrain }: MLPipelinePageProps) {
  const [running, setRunning] = useState(false);
  const latest = runs[0] ?? null;

  const handleRetrain = async () => {
    setRunning(true);
    try {
      await onRetrain();
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            ML Clustering Pipeline &amp; Drift Monitoring
          </h2>
          <p className="text-xs text-slate-500">
            Versioned TF-IDF + Agglomerative Clustering artifacts with automated silhouette &amp;
            vocabulary drift checks
          </p>
        </div>
        <button
          onClick={() => void handleRetrain()}
          disabled={running}
          className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-xs sm:text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-60"
        >
          {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
          Run Pipeline Now
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          label="Latest Silhouette"
          value={
            latest?.silhouette_score !== null && latest?.silhouette_score !== undefined
              ? latest.silhouette_score.toFixed(3)
              : "N/A"
          }
          subtext="Cluster separation quality"
          icon={Activity}
          tone="blue"
        />
        <MetricCard
          label="Recurring Clusters"
          value={latest?.recurring_cluster_count ?? 0}
          subtext={`Out of ${latest?.cluster_count ?? 0} total`}
          icon={ShieldCheck}
          tone="emerald"
        />
        <MetricCard
          label="Issues Indexed"
          value={latest?.issue_count ?? 0}
          subtext={latest ? `Run time ${latest.duration_ms}ms` : "No runs yet"}
          icon={CheckCircle2}
          tone="slate"
        />
        <MetricCard
          label="Drift Status"
          value={latest?.drift_detected ? "Detected" : "Healthy"}
          subtext={latest?.drift_reason ?? "Within quality thresholds"}
          icon={AlertTriangle}
          tone={latest?.drift_detected ? "rose" : "emerald"}
        />
      </div>

      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-900">Pipeline Execution History</h3>
        </div>
        {runs.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No ML pipeline runs recorded yet. Upload a report or click &ldquo;Run Pipeline
            Now&rdquo;.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-3 px-4 font-medium">Model Version</th>
                  <th className="py-3 px-4 font-medium">Trigger</th>
                  <th className="py-3 px-4 font-medium text-right">Issues</th>
                  <th className="py-3 px-4 font-medium text-right">Clusters</th>
                  <th className="py-3 px-4 font-medium text-right">Recurring</th>
                  <th className="py-3 px-4 font-medium text-right">Silhouette</th>
                  <th className="py-3 px-4 font-medium">Drift</th>
                  <th className="py-3 px-4 font-medium text-right">Duration</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {runs.map((run) => (
                  <tr key={run.id} className="hover:bg-slate-50/70">
                    <td className="py-3 px-4 font-mono text-xs font-medium text-slate-900">
                      {run.model_version}
                    </td>
                    <td className="py-3 px-4 text-xs text-slate-600">{run.trigger}</td>
                    <td className="py-3 px-4 text-right">{run.issue_count}</td>
                    <td className="py-3 px-4 text-right">{run.cluster_count}</td>
                    <td className="py-3 px-4 text-right font-semibold text-slate-900">
                      {run.recurring_cluster_count}
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-xs">
                      {run.silhouette_score !== null ? run.silhouette_score.toFixed(3) : "—"}
                    </td>
                    <td className="py-3 px-4">
                      {run.drift_detected ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-medium text-rose-700">
                          Drift
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700">
                          OK
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-right text-xs text-slate-500">
                      {run.duration_ms}ms
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
