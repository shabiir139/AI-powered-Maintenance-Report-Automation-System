"""SQLAlchemy 2.0 ORM models for Maintenance Reports, Issues, Clusters, and ML Runs."""

from datetime import UTC, date, datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class SeverityLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ReportStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


class MaintenanceReport(Base):
    """Uploaded maintenance PDF report and its extracted/summarised metadata."""

    __tablename__ = "maintenance_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(512), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    report_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    facility: Mapped[str | None] = mapped_column(String(120), nullable=True)
    technician: Mapped[str | None] = mapped_column(String(120), nullable=True)

    raw_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    ai_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    recommended_actions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    llm_provider_used: Mapped[str] = mapped_column(String(64), nullable=False, default="pending")

    overall_severity: Mapped[str] = mapped_column(
        String(20), nullable=False, default=SeverityLevel.MEDIUM.value, index=True
    )
    total_downtime_hours: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=ReportStatus.PENDING.value, index=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    issues: Mapped[list["MaintenanceIssue"]] = relationship(
        "MaintenanceIssue",
        back_populates="report",
        cascade="all, delete-orphan",
    )


class RecurringCluster(Base):
    """ML-discovered recurring equipment issue cluster."""

    __tablename__ = "recurring_clusters"
    __table_args__ = (UniqueConstraint("cluster_key", name="uq_recurring_cluster_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    cluster_key: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    failure_mode: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    root_cause_hypothesis: Mapped[str] = mapped_column(Text, nullable=False, default="")
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False, default="")
    top_keywords: Mapped[str] = mapped_column(String(255), nullable=False, default="")

    occurrence_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    affected_equipment_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    affected_equipment_list: Mapped[str] = mapped_column(Text, nullable=False, default="")
    total_downtime_hours: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    avg_similarity: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    severity_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_recurring: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)

    first_seen: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_seen: Mapped[date | None] = mapped_column(Date, nullable=True)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False, default="v0")

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    issues: Mapped[list["MaintenanceIssue"]] = relationship(
        "MaintenanceIssue",
        back_populates="cluster",
    )


class MaintenanceIssue(Base):
    """Individual structured equipment issue extracted from a maintenance report."""

    __tablename__ = "maintenance_issues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("maintenance_reports.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    cluster_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("recurring_clusters.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    equipment_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    equipment_name: Mapped[str] = mapped_column(String(160), nullable=False)
    component: Mapped[str | None] = mapped_column(String(120), nullable=True)
    issue_title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    root_cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    action_taken: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_mode: Mapped[str] = mapped_column(
        String(80), nullable=False, default="general_wear", index=True
    )
    severity: Mapped[str] = mapped_column(
        String(20), nullable=False, default=SeverityLevel.MEDIUM.value, index=True
    )
    downtime_hours: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    reported_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    similarity_to_cluster: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )

    report: Mapped["MaintenanceReport"] = relationship("MaintenanceReport", back_populates="issues")
    cluster: Mapped["RecurringCluster | None"] = relationship(
        "RecurringCluster", back_populates="issues"
    )


class MLPipelineRun(Base):
    """Audit and observability record for each ML clustering pipeline execution."""

    __tablename__ = "ml_pipeline_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    trigger: Mapped[str] = mapped_column(String(32), nullable=False, default="manual")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="completed")
    issue_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cluster_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    recurring_cluster_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    silhouette_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    drift_detected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    drift_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    metrics_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    artifact_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
