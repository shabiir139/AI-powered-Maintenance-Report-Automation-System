"""ML pipeline control and observability endpoints."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.ml.pipeline import run_ml_pipeline
from app.models.maintenance import MLPipelineRun
from app.schemas.maintenance import MLPipelineRunOut

router = APIRouter(prefix="/ml", tags=["ML Pipeline"])


def _serialize_run(run: MLPipelineRun) -> MLPipelineRunOut:
    metrics: dict[str, Any] = {}
    if run.metrics_json:
        try:
            metrics = json.loads(run.metrics_json)
        except json.JSONDecodeError:
            metrics = {}
    return MLPipelineRunOut(
        id=run.id,
        model_version=run.model_version,
        trigger=run.trigger,
        status=run.status,
        issue_count=run.issue_count,
        cluster_count=run.cluster_count,
        recurring_cluster_count=run.recurring_cluster_count,
        silhouette_score=run.silhouette_score,
        drift_detected=run.drift_detected,
        drift_reason=run.drift_reason,
        metrics=metrics,
        artifact_path=run.artifact_path,
        duration_ms=run.duration_ms,
        created_at=run.created_at,
    )


@router.post("/retrain", response_model=MLPipelineRunOut)
def trigger_ml_retrain(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> MLPipelineRunOut:
    """Re-run the recurring issue clustering and drift evaluation pipeline."""
    run = run_ml_pipeline(db, settings, trigger="api_manual")
    return _serialize_run(run)


@router.get("/runs", response_model=list[MLPipelineRunOut])
def list_ml_runs(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[MLPipelineRunOut]:
    """List recent ML pipeline executions with evaluation metrics and drift flags."""
    runs = db.query(MLPipelineRun).order_by(MLPipelineRun.created_at.desc()).limit(limit).all()
    return [_serialize_run(r) for r in runs]


@router.get("/metrics", response_model=dict[str, Any])
def get_latest_ml_metrics(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return latest model evaluation metrics payload for monitoring dashboards."""
    latest = db.query(MLPipelineRun).order_by(MLPipelineRun.created_at.desc()).first()
    if latest is None:
        return {"status": "no_runs_yet"}
    return _serialize_run(latest).model_dump(mode="json")
