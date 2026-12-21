"""Unit tests for PDF extraction and metadata parsing."""

from pathlib import Path

from app.services.pdf_extractor import PDFExtractor
from tests.conftest import make_test_pdf


def test_extracts_header_and_multiple_issues(tmp_path: Path) -> None:
    pdf_path = tmp_path / "multi.pdf"
    make_test_pdf(
        pdf_path,
        [
            "Maintenance Log",
            "Report Date: 2026-09-01",
            "Facility: Plant B",
            "Technician: Jordan Lee",
            "Issue #1",
            "Equipment ID: PMP-201",
            "Equipment Name: Feed Pump 201",
            "Issue Title: Mechanical seal leak",
            "Severity: Critical",
            "Downtime: 90 minutes",
            "Description: Coolant leakage observed around mechanical seal face.",
            "Issue #2",
            "Equipment ID: CMP-302",
            "Equipment Name: Air Compressor 302",
            "Issue Title: Discharge overheating",
            "Severity: High",
            "Downtime: 3.5 hours",
            "Description: Thermal trip occurred due to fouled cooling radiator fins.",
        ],
    )

    extracted = PDFExtractor().extract_from_path(pdf_path)

    assert extracted.page_count == 1
    assert str(extracted.report_date) == "2026-09-01"
    assert extracted.facility == "Plant B"
    assert extracted.technician == "Jordan Lee"
    assert len(extracted.issues) == 2

    first, second = extracted.issues
    assert first.equipment_id == "PMP-201"
    assert first.severity == "critical"
    assert first.downtime_hours == 1.5
    assert second.equipment_id == "CMP-302"
    assert second.downtime_hours == 3.5
