"""Endpoints for uploading, listing, inspecting, downloading, and deleting PDF reports."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.ml.pipeline import run_ml_pipeline
from app.models.maintenance import MaintenanceReport
from app.schemas.maintenance import (
    IssueOut,
    ReportDetail,
    ReportListItem,
    ReportUploadResponse,
)
from app.services.pipeline_runner import ReportPipelineRunner

router = APIRouter(prefix="/reports", tags=["Reports"])


def _to_list_item(report: MaintenanceReport) -> ReportListItem:
    return ReportListItem(
        id=report.id,
        filename=report.filename,
        page_count=report.page_count,
        report_date=report.report_date,
        facility=report.facility,
        technician=report.technician,
        overall_severity=report.overall_severity,
        total_downtime_hours=report.total_downtime_hours,
        status=report.status,
        llm_provider_used=report.llm_provider_used,
        issue_count=len(report.issues),
        ai_summary=report.ai_summary,
        created_at=report.created_at,
    )


def _to_detail(report: MaintenanceReport) -> ReportDetail:
    return ReportDetail(
        id=report.id,
        filename=report.filename,
        page_count=report.page_count,
        file_size_bytes=report.file_size_bytes,
        report_date=report.report_date,
        facility=report.facility,
        technician=report.technician,
        overall_severity=report.overall_severity,
        total_downtime_hours=report.total_downtime_hours,
        status=report.status,
        llm_provider_used=report.llm_provider_used,
        issue_count=len(report.issues),
        ai_summary=report.ai_summary,
        recommended_actions=report.recommended_actions,
        raw_text_preview=report.raw_text[:2500],
        error_message=report.error_message,
        created_at=report.created_at,
        issues=[IssueOut.model_validate(issue) for issue in report.issues],
    )


@router.post("/upload", response_model=ReportUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_report(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ReportUploadResponse:
    """Upload a maintenance PDF report, run extraction + LLM summary + ML clustering."""
    filename = file.filename or "report.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are supported.",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(file_bytes) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.max_upload_size_mb} MB.",
        )
    if not file_bytes.startswith(b"%PDF"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF header. Please upload a valid PDF document.",
        )

    runner = ReportPipelineRunner(settings)
    try:
        result = runner.ingest_pdf(db, filename=filename, file_bytes=file_bytes, trigger_ml=True)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process maintenance report: {exc}",
        ) from exc

    message = (
        "Duplicate PDF detected — returning previously processed report."
        if result.duplicate
        else "Report extracted, summarized, stored, and clustered successfully."
    )
    return ReportUploadResponse(
        report=_to_detail(result.report),
        ml_run_version=result.ml_run_version,
        duplicate=result.duplicate,
        message=message,
    )


@router.get("", response_model=list[ReportListItem])
def list_reports(
    severity: str | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[ReportListItem]:
    """List uploaded maintenance reports with optional severity/text filtering."""
    query = db.query(MaintenanceReport).options(joinedload(MaintenanceReport.issues))
    if severity:
        query = query.filter(MaintenanceReport.overall_severity == severity.lower())
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            (MaintenanceReport.filename.ilike(pattern))
            | (MaintenanceReport.ai_summary.ilike(pattern))
            | (MaintenanceReport.facility.ilike(pattern))
        )
    reports = query.order_by(MaintenanceReport.created_at.desc()).all()
    return [_to_list_item(r) for r in reports]


@router.get("/{report_id}", response_model=ReportDetail)
def get_report(report_id: int, db: Session = Depends(get_db)) -> ReportDetail:
    """Fetch detailed extracted issues and AI summary for a single report."""
    report = (
        db.query(MaintenanceReport)
        .options(joinedload(MaintenanceReport.issues))
        .filter(MaintenanceReport.id == report_id)
        .first()
    )
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    return _to_detail(report)


@router.get("/{report_id}/file")
def download_report_pdf(report_id: int, db: Session = Depends(get_db)) -> FileResponse:
    """Stream the original uploaded PDF report."""
    report = db.query(MaintenanceReport).filter(MaintenanceReport.id == report_id).first()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    pdf_path = Path(report.stored_path)
    if not pdf_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Stored PDF file is missing."
        )
    return FileResponse(path=pdf_path, media_type="application/pdf", filename=report.filename)


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(
    report_id: int,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> None:
    """Delete a report, remove its stored PDF, and refresh recurring issue clusters."""
    report = db.query(MaintenanceReport).filter(MaintenanceReport.id == report_id).first()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    pdf_path = Path(report.stored_path)
    db.delete(report)
    db.commit()

    if pdf_path.exists():
        pdf_path.unlink(missing_ok=True)

    run_ml_pipeline(db, settings, trigger="report_delete")
