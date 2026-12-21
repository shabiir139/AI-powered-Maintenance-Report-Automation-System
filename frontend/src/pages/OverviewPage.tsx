import { AlertTriangle, Clock, DollarSign, FileText, Repeat2 } from "lucide-react";
import type { InsightsSummary, RecurringCluster, TrendPoint } from "../types/maintenance";
import {
  FailureModesChart,
  SeverityDonutChart,
  TopEquipmentChart,
  TrendsChart,
} from "../components/Charts";
import { MetricCard } from "../components/MetricCard";
import { RecurringTable } from "../components/RecurringTable";

interface OverviewPageProps {
  summary: InsightsSummary;
  trends: TrendPoint[];
  recurring: RecurringCluster[];
  onViewAllRecurring: () => void;
}

export function OverviewPage({
  summary,
  trends,
  recurring,
  onViewAllRecurring,
}: OverviewPageProps) {
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <MetricCard
          label="Reports Processed"
          value={summary.total_reports}
          subtext={`${summary.total_issues} extracted issues`}
          icon={FileText}
          tone="blue"
        />
        <MetricCard
          label="Recurring Clusters"
          value={summary.recurring_clusters}
          subtext={`${summary.recurrence_rate_pct}% recurrence rate`}
          icon={Repeat2}
          tone="amber"
        />
        <MetricCard
          label="Critical Issues"
          value={summary.critical_issues}
          subtext={`${summary.affected_equipment_count} unique assets`}
          icon={AlertTriangle}
          tone="rose"
        />
        <MetricCard
          label="Total Downtime"
          value={`${summary.total_downtime_hours.toFixed(1)}h`}
          subtext={`MTTR ${summary.mttr_hours.toFixed(1)}h / issue`}
          icon={Clock}
          tone="slate"
        />
        <MetricCard
          label="Est. Downtime Cost"
          value={`$${Math.round(summary.estimated_downtime_cost_usd).toLocaleString()}`}
          subtext="Based on hourly rate"
          icon={DollarSign}
          tone="emerald"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card p-5 lg:col-span-2">
          <h2 className="text-sm font-semibold text-slate-900">
            Maintenance Issues &amp; Downtime Trend
          </h2>
          <p className="text-xs text-slate-500 mb-4">Monthly aggregation computed via Pandas</p>
          <TrendsChart data={trends} />
        </div>

        <div className="card p-5">
          <h2 className="text-sm font-semibold text-slate-900">Severity Distribution</h2>
          <p className="text-xs text-slate-500 mb-4">Breakdown of extracted equipment faults</p>
          <SeverityDonutChart summary={summary} />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <h2 className="text-sm font-semibold text-slate-900">Failure Mode Pareto</h2>
          <p className="text-xs text-slate-500 mb-4">Standardized failure categories</p>
          <FailureModesChart summary={summary} />
        </div>

        <div className="card p-5">
          <h2 className="text-sm font-semibold text-slate-900">Top Assets by Downtime</h2>
          <p className="text-xs text-slate-500 mb-4">Equipment requiring priority review</p>
          <TopEquipmentChart summary={summary} />
        </div>
      </div>

      <div className="card p-5">
        <div className="flex items-center justify-between gap-4 mb-4">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">Top Recurring Equipment Problems</h2>
            <p className="text-xs text-slate-500">
              Automatically grouped using TF-IDF &amp; cosine similarity clustering
            </p>
          </div>
          <button
            onClick={onViewAllRecurring}
            className="text-xs font-medium text-brand-600 hover:text-brand-700"
          >
            View all →
          </button>
        </div>
        <RecurringTable clusters={recurring} />
      </div>
    </div>
  );
}
