import { useCallback, useEffect, useState } from "react";
import { AlertCircle, Loader2 } from "lucide-react";
import { api } from "./api/client";
import { Layout, type NavTab } from "./components/Layout";
import { ReportDrawer } from "./components/ReportDrawer";
import { UploadModal } from "./components/UploadModal";
import { MLPipelinePage } from "./pages/MLPipelinePage";
import { OverviewPage } from "./pages/OverviewPage";
import { RecurringIssuesPage } from "./pages/RecurringIssuesPage";
import { ReportsPage } from "./pages/ReportsPage";
import type {
  EquipmentInsight,
  InsightsSummary,
  MLPipelineRun,
  RecurringCluster,
  ReportDetail,
  ReportListItem,
  TrendPoint,
} from "./types/maintenance";

const EMPTY_SUMMARY: InsightsSummary = {
  total_reports: 0,
  total_issues: 0,
  recurring_clusters: 0,
  affected_equipment_count: 0,
  critical_issues: 0,
  total_downtime_hours: 0,
  estimated_downtime_cost_usd: 0,
  mttr_hours: 0,
  recurrence_rate_pct: 0,
  severity_breakdown: { low: 0, medium: 0, high: 0, critical: 0 },
  failure_mode_breakdown: [],
  top_equipment: [],
  last_ml_model_version: null,
  last_ml_silhouette: null,
};

export default function App() {
  const [activeTab, setActiveTab] = useState<NavTab>("overview");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [uploadOpen, setUploadOpen] = useState(false);

  const [summary, setSummary] = useState<InsightsSummary>(EMPTY_SUMMARY);
  const [trends, setTrends] = useState<TrendPoint[]>([]);
  const [reports, setReports] = useState<ReportListItem[]>([]);
  const [recurring, setRecurring] = useState<RecurringCluster[]>([]);
  const [allClusters, setAllClusters] = useState<RecurringCluster[]>([]);
  const [equipment, setEquipment] = useState<EquipmentInsight[]>([]);
  const [mlRuns, setMlRuns] = useState<MLPipelineRun[]>([]);
  const [selectedReport, setSelectedReport] = useState<ReportDetail | null>(null);

  const loadDashboard = useCallback(async () => {
    try {
      setError(null);
      const [sum, tr, reps, rec, allCl, eq, runs] = await Promise.all([
        api.getSummary(),
        api.getTrends(),
        api.getReports(),
        api.getRecurring(false),
        api.getRecurring(true),
        api.getEquipment(),
        api.getMLRuns(),
      ]);
      setSummary(sum);
      setTrends(tr);
      setReports(reps);
      setRecurring(rec);
      setAllClusters(allCl);
      setEquipment(eq);
      setMlRuns(runs);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to connect to the MaintainAI backend API."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const handleSelectReport = async (id: number) => {
    try {
      const detail = await api.getReport(id);
      setSelectedReport(detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load report details.");
    }
  };

  const handleDeleteReport = async (id: number) => {
    try {
      await api.deleteReport(id);
      if (selectedReport?.id === id) {
        setSelectedReport(null);
      }
      await loadDashboard();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete report.");
    }
  };

  const handleRetrainML = async () => {
    try {
      await api.triggerMLRetrain();
      await loadDashboard();
    } catch (err) {
      setError(err instanceof Error ? err.message : "ML pipeline execution failed.");
    }
  };

  return (
    <Layout
      activeTab={activeTab}
      onSelectTab={setActiveTab}
      onOpenUpload={() => setUploadOpen(true)}
      modelVersion={summary.last_ml_model_version}
    >
      {error ? (
        <div className="mb-5 flex items-center gap-2.5 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span className="flex-1">{error}</span>
          <button
            onClick={() => void loadDashboard()}
            className="text-xs font-semibold underline hover:text-rose-900"
          >
            Retry
          </button>
        </div>
      ) : null}

      {loading ? (
        <div className="py-24 flex flex-col items-center justify-center gap-3 text-slate-500">
          <Loader2 className="h-7 w-7 animate-spin text-brand-600" />
          <p className="text-sm">Loading maintenance intelligence...</p>
        </div>
      ) : (
        <>
          {activeTab === "overview" ? (
            <OverviewPage
              summary={summary}
              trends={trends}
              recurring={recurring}
              onViewAllRecurring={() => setActiveTab("recurring")}
            />
          ) : null}
          {activeTab === "reports" ? (
            <ReportsPage
              reports={reports}
              onSelectReport={(id) => void handleSelectReport(id)}
              onDeleteReport={(id) => void handleDeleteReport(id)}
              onOpenUpload={() => setUploadOpen(true)}
            />
          ) : null}
          {activeTab === "recurring" ? (
            <RecurringIssuesPage
              clusters={recurring}
              allClusters={allClusters}
              equipment={equipment}
            />
          ) : null}
          {activeTab === "ml" ? (
            <MLPipelinePage runs={mlRuns} onRetrain={handleRetrainML} />
          ) : null}
        </>
      )}

      <UploadModal
        open={uploadOpen}
        onClose={() => setUploadOpen(false)}
        onUploaded={() => void loadDashboard()}
      />
      <ReportDrawer
        report={selectedReport}
        onClose={() => setSelectedReport(null)}
        onDelete={(id) => void handleDeleteReport(id)}
      />
    </Layout>
  );
}
