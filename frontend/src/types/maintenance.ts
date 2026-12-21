export type Severity = "low" | "medium" | "high" | "critical";

export interface Issue {
  id: number;
  report_id: number;
  cluster_id: number | null;
  equipment_id: string;
  equipment_name: string;
  component: string | null;
  issue_title: string;
  description: string;
  root_cause: string | null;
  action_taken: string | null;
  failure_mode: string;
  severity: Severity;
  downtime_hours: number;
  reported_date: string | null;
  similarity_to_cluster: number;
}

export interface ReportListItem {
  id: number;
  filename: string;
  page_count: number;
  report_date: string | null;
  facility: string | null;
  technician: string | null;
  overall_severity: Severity;
  total_downtime_hours: number;
  status: string;
  llm_provider_used: string;
  issue_count: number;
  ai_summary: string;
  created_at: string;
}

export interface ReportDetail extends ReportListItem {
  file_size_bytes: number;
  recommended_actions: string;
  raw_text_preview: string;
  error_message: string | null;
  issues: Issue[];
}

export interface ReportUploadResponse {
  report: ReportDetail;
  ml_run_version: string | null;
  duplicate: boolean;
  message: string;
}

export interface RecurringCluster {
  id: number;
  cluster_key: string;
  title: string;
  failure_mode: string;
  summary: string;
  root_cause_hypothesis: string;
  recommended_action: string;
  top_keywords: string[];
  occurrence_count: number;
  affected_equipment_count: number;
  affected_equipment: string[];
  total_downtime_hours: number;
  avg_similarity: number;
  severity_score: number;
  is_recurring: boolean;
  first_seen: string | null;
  last_seen: string | null;
  model_version: string;
  sample_issues: Issue[];
}

export interface InsightsSummary {
  total_reports: number;
  total_issues: number;
  recurring_clusters: number;
  affected_equipment_count: number;
  critical_issues: number;
  total_downtime_hours: number;
  estimated_downtime_cost_usd: number;
  mttr_hours: number;
  recurrence_rate_pct: number;
  severity_breakdown: Record<Severity, number>;
  failure_mode_breakdown: Array<{
    failure_mode: string;
    label: string;
    count: number;
    downtime_hours: number;
  }>;
  top_equipment: Array<{
    equipment_id: string;
    equipment_name: string;
    issue_count: number;
    downtime_hours: number;
    recurring_count: number;
    estimated_cost_usd: number;
  }>;
  last_ml_model_version: string | null;
  last_ml_silhouette: number | null;
}

export interface TrendPoint {
  period: string;
  issue_count: number;
  downtime_hours: number;
  critical_count: number;
  report_count: number;
}

export interface EquipmentInsight {
  equipment_id: string;
  equipment_name: string;
  issue_count: number;
  recurring_issue_count: number;
  total_downtime_hours: number;
  estimated_cost_usd: number;
  avg_downtime_hours: number;
  max_severity: Severity;
  top_failure_mode: string;
  last_incident_date: string | null;
}

export interface MLPipelineRun {
  id: number;
  model_version: string;
  trigger: string;
  status: string;
  issue_count: number;
  cluster_count: number;
  recurring_cluster_count: number;
  silhouette_score: number | null;
  drift_detected: boolean;
  drift_reason: string | null;
  metrics: Record<string, unknown>;
  artifact_path: string | null;
  duration_ms: number;
  created_at: string;
}
