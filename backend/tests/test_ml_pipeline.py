"""Tests for ML clustering pipeline, evaluation metrics, and artifact persistence."""

from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.ml.clustering import IssueRecordForML, RecurringIssueClusterer
from app.ml.evaluator import evaluate_clustering
from app.ml.pipeline import run_ml_pipeline
from app.models.maintenance import MaintenanceIssue, MaintenanceReport, RecurringCluster


def test_clusterer_groups_recurring_faults() -> None:
    records = [
        IssueRecordForML(
            id=1,
            equipment_id="PMP-101",
            component="Bearing",
            issue_title="Elevated bearing vibration",
            description="Drive-end bearing vibration spalling dry lubrication",
            root_cause="Lack of grease",
            failure_mode="bearing_wear",
            severity="high",
            downtime_hours=4.0,
        ),
        IssueRecordForML(
            id=2,
            equipment_id="PMP-103",
            component="Bearing",
            issue_title="Excessive bearing vibration",
            description="High bearing vibration noise and raceway wear from lubrication loss",
            root_cause="Blocked grease line",
            failure_mode="bearing_wear",
            severity="high",
            downtime_hours=3.0,
        ),
        IssueRecordForML(
            id=3,
            equipment_id="PMP-201",
            component="Seal",
            issue_title="Mechanical seal leak",
            description="Active mechanical seal fluid leak and worn elastomer gasket",
            root_cause="Thermal cycling",
            failure_mode="seal_leak",
            severity="medium",
            downtime_hours=2.0,
        ),
        IssueRecordForML(
            id=4,
            equipment_id="PMP-202",
            component="Seal",
            issue_title="Mechanical seal leakage",
            description="Coolant leaking from mechanical seal face and damaged gasket",
            root_cause="Seal wear",
            failure_mode="seal_leak",
            severity="medium",
            downtime_hours=2.5,
        ),
    ]
    artifacts = RecurringIssueClusterer(similarity_threshold=0.25).fit_predict(records)
    recurring = [c for c in artifacts.clusters if c.is_recurring]
    assert len(recurring) == 2

    evaluation = evaluate_clustering(artifacts)
    assert evaluation.recurring_cluster_count == 2
    assert evaluation.silhouette is not None
    assert evaluation.silhouette > 0.2


def test_end_to_end_ml_pipeline_persists_clusters_and_artifacts(
    db_session: Session,
    test_settings: Settings,
) -> None:
    report = MaintenanceReport(
        filename="seed.pdf",
        stored_path="seed.pdf",
        content_hash="hash-seed-1",
        file_size_bytes=1234,
        status="processed",
    )
    db_session.add(report)
    db_session.flush()

    db_session.add_all(
        [
            MaintenanceIssue(
                report_id=report.id,
                equipment_id="PMP-101",
                equipment_name="Pump 101",
                issue_title="Mechanical seal leak",
                description="Mechanical seal leaking fluid around shaft gasket",
                failure_mode="seal_leak",
                severity="high",
                downtime_hours=3.0,
            ),
            MaintenanceIssue(
                report_id=report.id,
                equipment_id="PMP-102",
                equipment_name="Pump 102",
                issue_title="Mechanical seal leakage",
                description="Fluid seepage from worn mechanical seal and gasket",
                failure_mode="seal_leak",
                severity="medium",
                downtime_hours=2.0,
            ),
        ]
    )
    db_session.commit()

    run = run_ml_pipeline(db_session, test_settings, trigger="pytest")
    assert run.issue_count == 2
    assert run.recurring_cluster_count == 1
    assert run.artifact_path is not None
    assert (Path(run.artifact_path) / "metrics.json").exists()
    assert (Path(run.artifact_path) / "tfidf_vectorizer.joblib").exists()

    clusters = db_session.query(RecurringCluster).all()
    assert len(clusters) == 1
    assert clusters[0].is_recurring is True
    assert clusters[0].occurrence_count == 2
