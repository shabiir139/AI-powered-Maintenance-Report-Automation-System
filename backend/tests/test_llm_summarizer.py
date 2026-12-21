"""Tests for LLM summarization and failure mode classification."""

from datetime import date

from app.core.config import Settings
from app.services.llm_summarizer import LLMSummarizer, classify_failure_mode
from app.services.pdf_extractor import ExtractedReport, ParsedIssueDraft


def test_classify_failure_mode() -> None:
    assert classify_failure_mode("Drive-end bearing vibration and spalling") == "bearing_wear"
    assert classify_failure_mode("Mechanical seal fluid leak at gasket") == "seal_leak"
    assert classify_failure_mode("High temperature overheating alarm") == "overheating"
    assert (
        classify_failure_mode("VFD breaker tripped due to electrical fault") == "electrical_fault"
    )


def test_local_fallback_summarizer_produces_structured_output() -> None:
    extracted = ExtractedReport(
        raw_text="Sample text",
        page_count=1,
        content_hash="abc123",
        report_date=date(2026, 10, 1),
        facility="Plant A",
        technician="Taylor",
        issues=[
            ParsedIssueDraft(
                equipment_id="PMP-101",
                equipment_name="Transfer Pump 101",
                component="Bearing",
                issue_title="High bearing vibration",
                description="Bearing raceway wear and lubrication breakdown.",
                root_cause="Overdue greasing",
                action_taken="Replaced bearing",
                severity="critical",
                downtime_hours=5.0,
                reported_date=date(2026, 10, 1),
            )
        ],
    )
    settings = Settings(llm_provider="local_fallback")
    result = LLMSummarizer(settings).summarize(extracted)

    assert result.provider_used == "local_fallback"
    assert result.overall_severity == "critical"
    assert len(result.issues) == 1
    assert result.issues[0].failure_mode == "bearing_wear"
    assert result.recommended_actions
    assert "PMP-101" in result.summary
