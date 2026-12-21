"""Pandas-powered analytics service for dashboard KPIs, trends, Pareto, and Power BI export."""

from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.maintenance import (
    MaintenanceIssue,
    MaintenanceReport,
    MLPipelineRun,
    RecurringCluster,
)

_SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}


def _issues_dataframe(db: Session) -> pd.DataFrame:
    rows = (
        db.query(
            MaintenanceIssue.id,
            MaintenanceIssue.report_id,
            MaintenanceIssue.cluster_id,
            MaintenanceIssue.equipment_id,
            MaintenanceIssue.equipment_name,
            MaintenanceIssue.component,
            MaintenanceIssue.issue_title,
            MaintenanceIssue.failure_mode,
            MaintenanceIssue.severity,
            MaintenanceIssue.downtime_hours,
            MaintenanceIssue.reported_date,
            MaintenanceIssue.created_at,
            RecurringCluster.is_recurring,
            RecurringCluster.title.label("cluster_title"),
            MaintenanceReport.facility,
            MaintenanceReport.technician,
        )
        .join(MaintenanceReport, MaintenanceIssue.report_id == MaintenanceReport.id)
        .outerjoin(RecurringCluster, MaintenanceIssue.cluster_id == RecurringCluster.id)
        .all()
    )
    if not rows:
        return pd.DataFrame(
            columns=[
                "id",
                "report_id",
                "cluster_id",
                "equipment_id",
                "equipment_name",
                "component",
                "issue_title",
                "failure_mode",
                "severity",
                "downtime_hours",
                "reported_date",
                "created_at",
                "is_recurring",
                "cluster_title",
                "facility",
                "technician",
            ]
        )

    df = pd.DataFrame([row._asdict() for row in rows])
    df["downtime_hours"] = pd.to_numeric(df["downtime_hours"], errors="coerce").fillna(0.0)
    df["is_recurring"] = df["is_recurring"].fillna(False).astype(bool)
    df["severity_rank"] = df["severity"].map(_SEVERITY_ORDER).fillna(2).astype(int)
    df["event_date"] = pd.to_datetime(
        df["reported_date"].where(df["reported_date"].notna(), df["created_at"].dt.date),
        errors="coerce",
    )
    return df


class AnalyticsService:
    """Computes reliability KPIs and Power BI-ready datasets using Pandas."""

    def __init__(self, settings: Settings) -> None:
        self._hourly_cost = settings.ml_hourly_downtime_cost_usd

    def get_summary(self, db: Session) -> dict[str, Any]:
        total_reports = db.query(MaintenanceReport).count()
        recurring_clusters = (
            db.query(RecurringCluster).filter(RecurringCluster.is_recurring.is_(True)).count()
        )
        latest_run = db.query(MLPipelineRun).order_by(MLPipelineRun.created_at.desc()).first()

        df = _issues_dataframe(db)
        if df.empty:
            return {
                "total_reports": total_reports,
                "total_issues": 0,
                "recurring_clusters": recurring_clusters,
                "affected_equipment_count": 0,
                "critical_issues": 0,
                "total_downtime_hours": 0.0,
                "estimated_downtime_cost_usd": 0.0,
                "mttr_hours": 0.0,
                "recurrence_rate_pct": 0.0,
                "severity_breakdown": {"low": 0, "medium": 0, "high": 0, "critical": 0},
                "failure_mode_breakdown": [],
                "top_equipment": [],
                "last_ml_model_version": latest_run.model_version if latest_run else None,
                "last_ml_silhouette": latest_run.silhouette_score if latest_run else None,
            }

        total_issues = int(len(df))
        total_downtime = float(df["downtime_hours"].sum())
        recurring_issue_count = int(df["is_recurring"].sum())
        critical_issues = int((df["severity"] == "critical").sum())

        severity_counts = df["severity"].value_counts().to_dict()
        severity_breakdown = {
            lvl: int(severity_counts.get(lvl, 0)) for lvl in ("low", "medium", "high", "critical")
        }

        mode_df = (
            df.groupby("failure_mode", as_index=False)
            .agg(count=("id", "count"), downtime_hours=("downtime_hours", "sum"))
            .sort_values(by=["count", "downtime_hours"], ascending=False)
        )
        failure_mode_breakdown = [
            {
                "failure_mode": str(row["failure_mode"]),
                "label": str(row["failure_mode"]).replace("_", " ").title(),
                "count": int(row["count"]),
                "downtime_hours": round(float(row["downtime_hours"]), 2),
            }
            for row in mode_df.to_dict(orient="records")
        ]

        eq_df = (
            df.groupby(["equipment_id", "equipment_name"], as_index=False)
            .agg(
                issue_count=("id", "count"),
                downtime_hours=("downtime_hours", "sum"),
                recurring_count=("is_recurring", "sum"),
            )
            .sort_values(by=["downtime_hours", "issue_count"], ascending=False)
            .head(8)
        )
        top_equipment = [
            {
                "equipment_id": str(row["equipment_id"]),
                "equipment_name": str(row["equipment_name"]),
                "issue_count": int(row["issue_count"]),
                "downtime_hours": round(float(row["downtime_hours"]), 2),
                "recurring_count": int(row["recurring_count"]),
                "estimated_cost_usd": round(float(row["downtime_hours"]) * self._hourly_cost, 2),
            }
            for row in eq_df.to_dict(orient="records")
        ]

        return {
            "total_reports": total_reports,
            "total_issues": total_issues,
            "recurring_clusters": recurring_clusters,
            "affected_equipment_count": int(df["equipment_id"].nunique()),
            "critical_issues": critical_issues,
            "total_downtime_hours": round(total_downtime, 2),
            "estimated_downtime_cost_usd": round(total_downtime * self._hourly_cost, 2),
            "mttr_hours": round(total_downtime / total_issues, 2) if total_issues else 0.0,
            "recurrence_rate_pct": round((recurring_issue_count / total_issues) * 100, 1),
            "severity_breakdown": severity_breakdown,
            "failure_mode_breakdown": failure_mode_breakdown,
            "top_equipment": top_equipment,
            "last_ml_model_version": latest_run.model_version if latest_run else None,
            "last_ml_silhouette": latest_run.silhouette_score if latest_run else None,
        }

    def get_trends(self, db: Session) -> list[dict[str, Any]]:
        df = _issues_dataframe(db)
        if df.empty or df["event_date"].isna().all():
            return []

        df["period"] = df["event_date"].dt.to_period("M").astype(str)
        df["is_critical"] = (df["severity"] == "critical").astype(int)

        grouped = (
            df.groupby("period", as_index=False)
            .agg(
                issue_count=("id", "count"),
                downtime_hours=("downtime_hours", "sum"),
                critical_count=("is_critical", "sum"),
                report_count=("report_id", "nunique"),
            )
            .sort_values("period")
        )

        return [
            {
                "period": str(row["period"]),
                "issue_count": int(row["issue_count"]),
                "downtime_hours": round(float(row["downtime_hours"]), 2),
                "critical_count": int(row["critical_count"]),
                "report_count": int(row["report_count"]),
            }
            for row in grouped.to_dict(orient="records")
        ]

    def get_equipment_insights(self, db: Session) -> list[dict[str, Any]]:
        df = _issues_dataframe(db)
        if df.empty:
            return []

        rank_to_name = {v: k for k, v in _SEVERITY_ORDER.items()}
        records: list[dict[str, Any]] = []
        for (eq_id, eq_name), group in df.groupby(["equipment_id", "equipment_name"]):
            total_dt = float(group["downtime_hours"].sum())
            max_rank = int(group["severity_rank"].max())
            top_mode = str(group["failure_mode"].mode().iloc[0])
            last_dt = group["event_date"].max()
            last_date: date | None = last_dt.date() if pd.notna(last_dt) else None
            records.append(
                {
                    "equipment_id": str(eq_id),
                    "equipment_name": str(eq_name),
                    "issue_count": int(len(group)),
                    "recurring_issue_count": int(group["is_recurring"].sum()),
                    "total_downtime_hours": round(total_dt, 2),
                    "estimated_cost_usd": round(total_dt * self._hourly_cost, 2),
                    "avg_downtime_hours": round(total_dt / len(group), 2),
                    "max_severity": rank_to_name.get(max_rank, "medium"),
                    "top_failure_mode": top_mode,
                    "last_incident_date": last_date,
                }
            )

        records.sort(key=lambda r: (r["total_downtime_hours"], r["issue_count"]), reverse=True)
        return records

    def export_powerbi_csv(self, db: Session) -> str:
        """Export a clean flat analytical fact table formatted for Power BI ingestion."""
        df = _issues_dataframe(db)
        if df.empty:
            return (
                "issue_id,report_id,equipment_id,equipment_name,component,issue_title,"
                "failure_mode,severity,downtime_hours,estimated_cost_usd,is_recurring,"
                "cluster_title,facility,technician,reported_date\n"
            )

        export_df = pd.DataFrame(
            {
                "issue_id": df["id"],
                "report_id": df["report_id"],
                "equipment_id": df["equipment_id"],
                "equipment_name": df["equipment_name"],
                "component": df["component"].fillna(""),
                "issue_title": df["issue_title"],
                "failure_mode": df["failure_mode"],
                "severity": df["severity"],
                "downtime_hours": df["downtime_hours"].round(2),
                "estimated_cost_usd": (df["downtime_hours"] * self._hourly_cost).round(2),
                "is_recurring": df["is_recurring"],
                "cluster_title": df["cluster_title"].fillna("Unclustered"),
                "facility": df["facility"].fillna("Unknown"),
                "technician": df["technician"].fillna("Unknown"),
                "reported_date": df["event_date"].dt.strftime("%Y-%m-%d").fillna(""),
            }
        )
        return export_df.to_csv(index=False)
