import type {
  EquipmentInsight,
  InsightsSummary,
  MLPipelineRun,
  RecurringCluster,
  ReportDetail,
  ReportListItem,
  ReportUploadResponse,
  TrendPoint,
} from "../types/maintenance";

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const payload = (await response.json()) as { detail?: string };
      if (payload.detail) detail = payload.detail;
    } catch {
      // keep default error message
    }
    throw new Error(detail);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export const api = {
  getSummary: () => request<InsightsSummary>("/insights/summary"),
  getTrends: () => request<TrendPoint[]>("/insights/trends"),
  getEquipment: () => request<EquipmentInsight[]>("/insights/equipment"),
  getRecurring: (includeIsolated = false) =>
    request<RecurringCluster[]>(`/insights/recurring?include_isolated=${includeIsolated}`),
  getReports: (params?: { severity?: string; search?: string }) => {
    const query = new URLSearchParams();
    if (params?.severity) query.set("severity", params.severity);
    if (params?.search) query.set("search", params.search);
    const qs = query.toString();
    return request<ReportListItem[]>(`/reports${qs ? `?${qs}` : ""}`);
  },
  getReport: (id: number) => request<ReportDetail>(`/reports/${id}`),
  uploadReport: (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return request<ReportUploadResponse>("/reports/upload", {
      method: "POST",
      body: formData,
    });
  },
  deleteReport: (id: number) => request<void>(`/reports/${id}`, { method: "DELETE" }),
  getReportFileUrl: (id: number) => `${API_BASE}/reports/${id}/file`,
  getPowerBiExportUrl: () => `${API_BASE}/insights/export/powerbi`,
  getMLRuns: () => request<MLPipelineRun[]>("/ml/runs"),
  triggerMLRetrain: () => request<MLPipelineRun>("/ml/retrain", { method: "POST" }),
};
