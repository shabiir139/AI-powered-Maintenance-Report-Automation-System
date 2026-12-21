"""Initial schema for maintenance reports, issues, recurring clusters, and ML runs.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-21 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "maintenance_reports",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("stored_path", sa.String(length=512), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("page_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("report_date", sa.Date(), nullable=True),
        sa.Column("facility", sa.String(length=120), nullable=True),
        sa.Column("technician", sa.String(length=120), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("ai_summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("recommended_actions", sa.Text(), nullable=False, server_default=""),
        sa.Column("llm_provider_used", sa.String(length=64), nullable=False, server_default="pending"),
        sa.Column("overall_severity", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("total_downtime_hours", sa.Float(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("content_hash", name="uq_maintenance_reports_content_hash"),
    )
    op.create_index("ix_maintenance_reports_content_hash", "maintenance_reports", ["content_hash"])
    op.create_index("ix_maintenance_reports_report_date", "maintenance_reports", ["report_date"])
    op.create_index("ix_maintenance_reports_severity", "maintenance_reports", ["overall_severity"])
    op.create_index("ix_maintenance_reports_status", "maintenance_reports", ["status"])

    op.create_table(
        "recurring_clusters",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("cluster_key", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("failure_mode", sa.String(length=80), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("root_cause_hypothesis", sa.Text(), nullable=False, server_default=""),
        sa.Column("recommended_action", sa.Text(), nullable=False, server_default=""),
        sa.Column("top_keywords", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("occurrence_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("affected_equipment_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("affected_equipment_list", sa.Text(), nullable=False, server_default=""),
        sa.Column("total_downtime_hours", sa.Float(), nullable=False, server_default="0"),
        sa.Column("avg_similarity", sa.Float(), nullable=False, server_default="0"),
        sa.Column("severity_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("is_recurring", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("first_seen", sa.Date(), nullable=True),
        sa.Column("last_seen", sa.Date(), nullable=True),
        sa.Column("model_version", sa.String(length=64), nullable=False, server_default="v0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("cluster_key", name="uq_recurring_cluster_key"),
    )
    op.create_index("ix_recurring_clusters_cluster_key", "recurring_clusters", ["cluster_key"])
    op.create_index("ix_recurring_clusters_failure_mode", "recurring_clusters", ["failure_mode"])
    op.create_index("ix_recurring_clusters_is_recurring", "recurring_clusters", ["is_recurring"])

    op.create_table(
        "maintenance_issues",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column(
            "report_id",
            sa.Integer(),
            sa.ForeignKey("maintenance_reports.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "cluster_id",
            sa.Integer(),
            sa.ForeignKey("recurring_clusters.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("equipment_id", sa.String(length=80), nullable=False),
        sa.Column("equipment_name", sa.String(length=160), nullable=False),
        sa.Column("component", sa.String(length=120), nullable=True),
        sa.Column("issue_title", sa.String(length=220), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("root_cause", sa.Text(), nullable=True),
        sa.Column("action_taken", sa.Text(), nullable=True),
        sa.Column("failure_mode", sa.String(length=80), nullable=False, server_default="general_wear"),
        sa.Column("severity", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("downtime_hours", sa.Float(), nullable=False, server_default="0"),
        sa.Column("reported_date", sa.Date(), nullable=True),
        sa.Column("similarity_to_cluster", sa.Float(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_maintenance_issues_report_id", "maintenance_issues", ["report_id"])
    op.create_index("ix_maintenance_issues_cluster_id", "maintenance_issues", ["cluster_id"])
    op.create_index("ix_maintenance_issues_equipment_id", "maintenance_issues", ["equipment_id"])
    op.create_index("ix_maintenance_issues_failure_mode", "maintenance_issues", ["failure_mode"])
    op.create_index("ix_maintenance_issues_severity", "maintenance_issues", ["severity"])
    op.create_index("ix_maintenance_issues_reported_date", "maintenance_issues", ["reported_date"])

    op.create_table(
        "ml_pipeline_runs",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("model_version", sa.String(length=64), nullable=False),
        sa.Column("trigger", sa.String(length=32), nullable=False, server_default="manual"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="completed"),
        sa.Column("issue_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("cluster_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("recurring_cluster_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("silhouette_score", sa.Float(), nullable=True),
        sa.Column("drift_detected", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("drift_reason", sa.Text(), nullable=True),
        sa.Column("metrics_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("artifact_path", sa.String(length=512), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ml_pipeline_runs_model_version", "ml_pipeline_runs", ["model_version"])


def downgrade() -> None:
    op.drop_table("ml_pipeline_runs")
    op.drop_table("maintenance_issues")
    op.drop_table("recurring_clusters")
    op.drop_table("maintenance_reports")
