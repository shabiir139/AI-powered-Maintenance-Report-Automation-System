"""Pydantic v2 schemas for API requests and responses."""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class IssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    report_id: int
    cluster_id: int | None = None
    equipment_id: str
    equipment_name: str
    component: str | None = None
    issue_title: str
    description: str
    root_cause: str | None = None
    action_taken: str | None = None
    failure_mode: str
    severity: str
    downtime_hours: float
    reported_date: date | None = None
    similarity_to_cluster: float


class ReportListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    page_count: int
    report_date: date | None = None
    facility: str | None = None
    technician: str | None = None
    overall_severity: str
    total_downtime_hours: float
    status: str
    llm_provider_used: str
    issue_count: int = 0
    ai_summary: str
    created_at: datetime


class ReportDetail(ReportListItem):
    file_size_bytes: int
    recommended_actions: str
    raw_text_preview: str = ""
    error_message: str | None = None
    issues: list[IssueOut] = Field(default_factory=list)


class ReportUploadResponse(BaseModel):
    report: ReportDetail
    ml_run_version: str | None = None
    duplicate: bool = False
    message: str


class RecurringClusterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cluster_key: str
    title: str
    failure_mode: str
    summary: str
    root_cause_hypothesis: str
    recommended_action: str
    top_keywords: list[str] = Field(default_factory=list)
    occurrence_count: int
    affected_equipment_count: int
    affected_equipment: list[str] = Field(default_factory=list)
    total_downtime_hours: float
    avg_similarity: float
    severity_score: float
    is_recurring: bool
    first_seen: date | None = None
    last_seen: date | None = None
    model_version: str
    sample_issues: list[IssueOut] = Field(default_factory=list)


class InsightsSummary(BaseModel):
    total_reports: int
    total_issues: int
    recurring_clusters: int
    affected_equipment_count: int
    critical_issues: int
    total_downtime_hours: float
    estimated_downtime_cost_usd: float
    mttr_hours: float
    recurrence_rate_pct: float
    severity_breakdown: dict[str, int]
    failure_mode_breakdown: list[dict[str, Any]]
    top_equipment: list[dict[str, Any]]
    last_ml_model_version: str | None = None
    last_ml_silhouette: float | None = None


class TrendPoint(BaseModel):
    period: str
    issue_count: int
    downtime_hours: float
    critical_count: int
    report_count: int


class EquipmentInsight(BaseModel):
    equipment_id: str
    equipment_name: str
    issue_count: int
    recurring_issue_count: int
    total_downtime_hours: float
    estimated_cost_usd: float
    avg_downtime_hours: float
    max_severity: str
    top_failure_mode: str
    last_incident_date: date | None = None


class MLPipelineRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    model_version: str
    trigger: str
    status: str
    issue_count: int
    cluster_count: int
    recurring_cluster_count: int
    silhouette_score: float | None = None
    drift_detected: bool
    drift_reason: str | None = None
    metrics: dict[str, Any] = Field(default_factory=dict)
    artifact_path: str | None = None
    duration_ms: int
    created_at: datetime


class HealthResponse(BaseModel):
    status: str
    service: str
    environment: str
    database: str
    version: str = "1.0.0"
