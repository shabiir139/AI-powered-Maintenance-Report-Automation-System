"""Reproducible ML pipeline runner & CLI (`python -m app.ml.pipeline`)."""

from __future__ import annotations

import json
import logging
import time
from datetime import UTC, date, datetime
from pathlib import Path

import joblib
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import SessionLocal, init_db
from app.ml.clustering import DiscoveredCluster, IssueRecordForML, RecurringIssueClusterer
from app.ml.evaluator import evaluate_clustering
from app.models.maintenance import MaintenanceIssue, MLPipelineRun, RecurringCluster

logger = logging.getLogger(__name__)

_SEVERITY_WEIGHT = {"low": 1.0, "medium": 2.0, "high": 3.5, "critical": 5.0}

_RECOMMENDED_BY_MODE: dict[str, tuple[str, str]] = {
    "bearing_wear": (
        "Insufficient lubrication, shaft misalignment, or fatigue beyond rated bearing L10 life.",
        "Implement periodic vibration monitoring, grease sampling, and precision laser alignment.",
    ),
    "seal_leak": (
        "Thermal cycling, dry-running, or elastomer degradation in mechanical seals/gaskets.",
        "Inspect seal flush systems, verify operating pressure envelope, "
        "and standardize seal kits.",
    ),
    "overheating": (
        "Fouled heat transfer surfaces, blocked airflow, or excessive load duty cycles.",
        "Schedule thermal imaging inspections, condenser/fin cleaning, and cooling fan checks.",
    ),
    "electrical_fault": (
        "Loose terminations, voltage transients, or insulation aging in control panels/VFDs.",
        "Perform IR thermography, tighten torque specs, and inspect surge/harmonic protection.",
    ),
    "pressure_drop": (
        "Particulate fouling in filters/strainers, valve sticking, or suction-side cavitation.",
        "Install differential pressure alerts and tighten preventive filter replacement cadence.",
    ),
    "belt_alignment": (
        "Pulley wear, improper belt tensioning, or structural baseplate loosening.",
        "Re-tension drives using sonic gauge and inspect sheaves for groove wear.",
    ),
    "corrosion": (
        "Moisture ingress, chemical exposure, or depleted protective coatings.",
        "Apply corrosion-inhibiting coatings and inspect cathodic/environmental seals.",
    ),
    "hydraulic_failure": (
        "Contaminated hydraulic oil, hose abrasion, or degraded cylinder packing.",
        "Run ISO fluid cleanliness tests and replace high-cycle hoses proactively.",
    ),
    "general_wear": (
        "Recurring operational fatigue or extended intervals between preventive inspections.",
        "Re-baseline PM intervals based on asset runtime hours and failure history.",
    ),
}


def _build_cluster_title(cluster: DiscoveredCluster) -> str:
    mode_label = cluster.dominant_failure_mode.replace("_", " ").title()
    keywords = [kw.title() for kw in cluster.top_keywords[:2]]
    if keywords:
        return f"{mode_label} — {', '.join(keywords)}"
    return f"Recurring {mode_label}"


def run_ml_pipeline(
    db: Session,
    settings: Settings,
    *,
    trigger: str = "manual",
) -> MLPipelineRun:
    """Execute the full clustering, evaluation, artifact persistence, and DB sync pipeline."""
    started = time.perf_counter()
    now_utc = datetime.now(UTC)
    model_version = f"cluster-{now_utc.strftime('%Y%m%dT%H%M%SZ')}"

    db_issues = db.query(MaintenanceIssue).order_by(MaintenanceIssue.id.asc()).all()
    records = [
        IssueRecordForML(
            id=issue.id,
            equipment_id=issue.equipment_id,
            component=issue.component,
            issue_title=issue.issue_title,
            description=issue.description,
            root_cause=issue.root_cause,
            failure_mode=issue.failure_mode,
            severity=issue.severity,
            downtime_hours=issue.downtime_hours,
        )
        for issue in db_issues
    ]

    # Look up previous vocabulary size for drift comparison
    prev_run = db.query(MLPipelineRun).order_by(MLPipelineRun.created_at.desc()).first()
    prev_vocab: int | None = None
    if prev_run and prev_run.metrics_json:
        try:
            prev_vocab = json.loads(prev_run.metrics_json).get("vocabulary_size")
        except json.JSONDecodeError:
            prev_vocab = None

    clusterer = RecurringIssueClusterer(
        similarity_threshold=settings.ml_similarity_threshold,
        min_samples=settings.ml_min_samples_for_clustering,
    )
    artifacts = clusterer.fit_predict(records)
    evaluation = evaluate_clustering(
        artifacts,
        min_silhouette_threshold=settings.ml_drift_silhouette_min,
        previous_vocabulary_size=prev_vocab,
    )

    # Clear existing cluster assignments and rebuild fresh consistent snapshot
    for issue in db_issues:
        issue.cluster_id = None
        issue.similarity_to_cluster = 0.0
    db.query(RecurringCluster).delete()
    db.flush()

    issue_by_id = {issue.id: issue for issue in db_issues}

    for rank, cluster in enumerate(artifacts.clusters, start=1):
        members = [issue_by_id[iid] for iid in cluster.issue_ids if iid in issue_by_id]
        if not members:
            continue

        equipment_ids = sorted({m.equipment_id for m in members})
        total_downtime = round(sum(m.downtime_hours for m in members), 2)
        sev_score = round(
            sum(_SEVERITY_WEIGHT.get(m.severity, 2.0) for m in members) / len(members), 2
        )
        dates: list[date] = [m.reported_date for m in members if m.reported_date is not None]
        first_seen = min(dates) if dates else None
        last_seen = max(dates) if dates else None

        root_cause_hyp, recommended = _RECOMMENDED_BY_MODE.get(
            cluster.dominant_failure_mode, _RECOMMENDED_BY_MODE["general_wear"]
        )
        title = _build_cluster_title(cluster)
        status_word = "recurring" if cluster.is_recurring else "isolated"
        summary = (
            f"Identified {len(members)} {status_word} incident(s) across "
            f"{len(equipment_ids)} asset(s) ({', '.join(equipment_ids[:5])}) "
            f"totaling {total_downtime:.1f}h downtime "
            f"(avg text similarity {cluster.avg_similarity:.2f})."
        )

        db_cluster = RecurringCluster(
            cluster_key=f"{cluster.dominant_failure_mode}-{rank:02d}",
            title=title[:200],
            failure_mode=cluster.dominant_failure_mode,
            summary=summary,
            root_cause_hypothesis=root_cause_hyp,
            recommended_action=recommended,
            top_keywords=",".join(cluster.top_keywords),
            occurrence_count=len(members),
            affected_equipment_count=len(equipment_ids),
            affected_equipment_list=",".join(equipment_ids),
            total_downtime_hours=total_downtime,
            avg_similarity=cluster.avg_similarity,
            severity_score=sev_score,
            is_recurring=cluster.is_recurring,
            first_seen=first_seen,
            last_seen=last_seen,
            model_version=model_version,
        )
        db.add(db_cluster)
        db.flush()

        for member in members:
            member.cluster_id = db_cluster.id
            member.similarity_to_cluster = cluster.similarities_by_issue.get(member.id, 0.0)

    # Persist versioned model artifact and evaluation report
    artifact_dir: Path = settings.ml_artifact_dir / model_version
    artifact_dir.mkdir(parents=True, exist_ok=True)
    model_path = artifact_dir / "tfidf_vectorizer.joblib"
    metrics_path = artifact_dir / "metrics.json"
    if records:
        joblib.dump(clusterer.vectorizer, model_path)
    metrics_payload = evaluation.to_dict() | {
        "model_version": model_version,
        "trigger": trigger,
        "similarity_threshold": settings.ml_similarity_threshold,
        "timestamp": now_utc.isoformat(),
    }
    metrics_path.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")

    # Also update latest symlink-free copy for CI/CD checks
    latest_metrics_path = settings.ml_artifact_dir / "latest_metrics.json"
    latest_metrics_path.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")

    duration_ms = int((time.perf_counter() - started) * 1000)
    run = MLPipelineRun(
        model_version=model_version,
        trigger=trigger,
        status="completed",
        issue_count=evaluation.issue_count,
        cluster_count=evaluation.cluster_count,
        recurring_cluster_count=evaluation.recurring_cluster_count,
        silhouette_score=evaluation.silhouette,
        drift_detected=evaluation.drift_detected,
        drift_reason=evaluation.drift_reason,
        metrics_json=json.dumps(metrics_payload),
        artifact_path=str(artifact_dir),
        duration_ms=duration_ms,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    logger.info(
        "ML pipeline %s finished: %d issues -> %d clusters (%d recurring), silhouette=%s, drift=%s",
        model_version,
        evaluation.issue_count,
        evaluation.cluster_count,
        evaluation.recurring_cluster_count,
        evaluation.silhouette,
        evaluation.drift_detected,
    )
    return run


def main() -> None:
    """CLI entrypoint for scheduled/CI ML pipeline execution."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = get_settings()
    settings.ensure_directories()
    init_db()
    with SessionLocal() as db:
        run = run_ml_pipeline(db, settings, trigger="cli_scheduled")
        print(
            json.dumps(
                {
                    "model_version": run.model_version,
                    "issue_count": run.issue_count,
                    "cluster_count": run.cluster_count,
                    "recurring_cluster_count": run.recurring_cluster_count,
                    "silhouette_score": run.silhouette_score,
                    "drift_detected": run.drift_detected,
                    "artifact_path": run.artifact_path,
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
