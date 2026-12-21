"""Analytics, recurring issue clusters, equipment breakdowns, and Power BI export endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models.maintenance import RecurringCluster
from app.schemas.maintenance import (
    EquipmentInsight,
    InsightsSummary,
    IssueOut,
    RecurringClusterOut,
    TrendPoint,
)
from app.services.analytics import AnalyticsService

router = APIRouter(prefix="/insights", tags=["Insights"])


@router.get("/summary", response_model=InsightsSummary)
def get_insights_summary(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> InsightsSummary:
    """Return high-level KPI metrics, failure mode Pareto, and top affected equipment."""
    service = AnalyticsService(settings)
    return InsightsSummary(**service.get_summary(db))


@router.get("/trends", response_model=list[TrendPoint])
def get_insights_trends(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[TrendPoint]:
    """Return monthly maintenance issue and downtime trend series."""
    service = AnalyticsService(settings)
    return [TrendPoint(**row) for row in service.get_trends(db)]


@router.get("/equipment", response_model=list[EquipmentInsight])
def get_equipment_insights(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[EquipmentInsight]:
    """Return per-equipment reliability statistics and estimated downtime cost."""
    service = AnalyticsService(settings)
    return [EquipmentInsight(**row) for row in service.get_equipment_insights(db)]


@router.get("/recurring", response_model=list[RecurringClusterOut])
def get_recurring_clusters(
    include_isolated: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> list[RecurringClusterOut]:
    """Return ML-detected recurring equipment problem clusters."""
    query = db.query(RecurringCluster).options(joinedload(RecurringCluster.issues))
    if not include_isolated:
        query = query.filter(RecurringCluster.is_recurring.is_(True))
    clusters = query.order_by(
        RecurringCluster.is_recurring.desc(),
        RecurringCluster.occurrence_count.desc(),
        RecurringCluster.total_downtime_hours.desc(),
    ).all()

    return [
        RecurringClusterOut(
            id=c.id,
            cluster_key=c.cluster_key,
            title=c.title,
            failure_mode=c.failure_mode,
            summary=c.summary,
            root_cause_hypothesis=c.root_cause_hypothesis,
            recommended_action=c.recommended_action,
            top_keywords=[kw for kw in c.top_keywords.split(",") if kw],
            occurrence_count=c.occurrence_count,
            affected_equipment_count=c.affected_equipment_count,
            affected_equipment=[eq for eq in c.affected_equipment_list.split(",") if eq],
            total_downtime_hours=c.total_downtime_hours,
            avg_similarity=c.avg_similarity,
            severity_score=c.severity_score,
            is_recurring=c.is_recurring,
            first_seen=c.first_seen,
            last_seen=c.last_seen,
            model_version=c.model_version,
            sample_issues=[IssueOut.model_validate(i) for i in c.issues[:5]],
        )
        for c in clusters
    ]


@router.get("/export/powerbi")
def export_powerbi_csv(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Response:
    """Download a flat CSV dataset ready for Power BI Desktop Web connector ingestion."""
    service = AnalyticsService(settings)
    csv_data = service.export_powerbi_csv(db)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=maintainai_powerbi_export.csv"},
    )
