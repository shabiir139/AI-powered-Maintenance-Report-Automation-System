"""End-to-end report ingestion pipeline: PDF -> Extract -> LLM -> PostgreSQL -> ML."""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.ml.pipeline import run_ml_pipeline
from app.models.maintenance import MaintenanceIssue, MaintenanceReport, ReportStatus
from app.services.llm_summarizer import LLMSummarizer
from app.services.pdf_extractor import PDFExtractor, compute_sha256

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class IngestionResult:
    report: MaintenanceReport
    ml_run_version: str | None
    duplicate: bool = False


class ReportPipelineRunner:
    """Coordinates PDF storage, parsing, LLM enrichment, DB commit, and ML re-clustering."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._extractor = PDFExtractor()
        self._summarizer = LLMSummarizer(settings)

    def ingest_pdf(
        self,
        db: Session,
        *,
        filename: str,
        file_bytes: bytes,
        trigger_ml: bool = True,
    ) -> IngestionResult:
        content_hash = compute_sha256(file_bytes)
        existing = (
            db.query(MaintenanceReport)
            .filter(MaintenanceReport.content_hash == content_hash)
            .first()
        )
        if existing is not None:
            return IngestionResult(report=existing, ml_run_version=None, duplicate=True)

        self._settings.upload_dir.mkdir(parents=True, exist_ok=True)
        safe_stem = Path(filename).stem[:60].replace(" ", "_")
        stored_name = f"{uuid.uuid4().hex[:12]}_{safe_stem}.pdf"
        stored_path = self._settings.upload_dir / stored_name
        stored_path.write_bytes(file_bytes)

        report = MaintenanceReport(
            filename=Path(filename).name,
            stored_path=str(stored_path),
            content_hash=content_hash,
            file_size_bytes=len(file_bytes),
            status=ReportStatus.PROCESSING.value,
        )
        db.add(report)
        db.flush()

        try:
            extracted = self._extractor.extract_from_path(stored_path)
            summary_result = self._summarizer.summarize(extracted)

            report.page_count = extracted.page_count
            report.report_date = extracted.report_date
            report.facility = extracted.facility
            report.technician = extracted.technician
            report.raw_text = extracted.raw_text
            report.ai_summary = summary_result.summary
            report.recommended_actions = "\n".join(summary_result.recommended_actions)
            report.llm_provider_used = summary_result.provider_used
            report.overall_severity = summary_result.overall_severity
            report.total_downtime_hours = round(
                sum(issue.downtime_hours for issue in summary_result.issues), 2
            )
            report.status = ReportStatus.PROCESSED.value

            for item in summary_result.issues:
                db.add(
                    MaintenanceIssue(
                        report_id=report.id,
                        equipment_id=item.equipment_id,
                        equipment_name=item.equipment_name,
                        component=item.component,
                        issue_title=item.issue_title,
                        description=item.description,
                        root_cause=item.root_cause,
                        action_taken=item.action_taken,
                        failure_mode=item.failure_mode,
                        severity=item.severity,
                        downtime_hours=item.downtime_hours,
                        reported_date=extracted.report_date,
                    )
                )

            db.commit()
            db.refresh(report)
        except Exception as exc:
            logger.exception("Failed processing report %s", filename)
            report.status = ReportStatus.FAILED.value
            report.error_message = str(exc)
            db.commit()
            db.refresh(report)
            raise

        ml_version: str | None = None
        if trigger_ml:
            run = run_ml_pipeline(db, self._settings, trigger="report_upload")
            ml_version = run.model_version
            db.refresh(report)

        return IngestionResult(report=report, ml_run_version=ml_version, duplicate=False)
