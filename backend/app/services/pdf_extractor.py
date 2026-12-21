"""PDF text extraction and deterministic metadata/issue parsing."""

from __future__ import annotations

import hashlib
import logging
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from pypdf import PdfReader

logger = logging.getLogger(__name__)

_DATE_PATTERNS = [
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%d-%m-%Y",
    "%B %d, %Y",
    "%b %d, %Y",
    "%d %B %Y",
    "%d %b %Y",
]


@dataclass(slots=True)
class ParsedIssueDraft:
    """Intermediate issue record extracted from raw PDF text before LLM enrichment."""

    equipment_id: str
    equipment_name: str
    component: str | None
    issue_title: str
    description: str
    root_cause: str | None
    action_taken: str | None
    severity: str
    downtime_hours: float
    reported_date: date | None


@dataclass(slots=True)
class ExtractedReport:
    """Structured result returned by PDFExtractor."""

    raw_text: str
    page_count: int
    content_hash: str
    report_date: date | None = None
    facility: str | None = None
    technician: str | None = None
    issues: list[ParsedIssueDraft] = field(default_factory=list)


def compute_sha256(file_bytes: bytes) -> str:
    """Return hexadecimal SHA-256 hash for idempotent uploads."""
    return hashlib.sha256(file_bytes).hexdigest()


def parse_date_string(value: str | None) -> date | None:
    """Parse common industrial report date formats."""
    if not value:
        return None
    cleaned = re.sub(r"\s+", " ", value.strip().rstrip(".,;"))
    for fmt in _DATE_PATTERNS:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None


def _normalize_severity(raw: str | None) -> str:
    if not raw:
        return "medium"
    lowered = raw.strip().lower()
    if any(k in lowered for k in ("critical", "emergency", "p1", "severe", "shutdown")):
        return "critical"
    if any(k in lowered for k in ("high", "major", "p2", "urgent")):
        return "high"
    if any(k in lowered for k in ("low", "minor", "p4", "cosmetic", "routine")):
        return "low"
    return "medium"


def _parse_downtime(raw: str | None) -> float:
    if not raw:
        return 0.0
    match = re.search(r"(\d+(?:\.\d+)?)\s*(hours?|hrs?|h|minutes?|mins?|m)?", raw, re.IGNORECASE)
    if not match:
        return 0.0
    value = float(match.group(1))
    unit = (match.group(2) or "h").lower()
    if unit.startswith("m"):
        return round(value / 60.0, 2)
    return round(value, 2)


def _extract_header_field(text: str, labels: tuple[str, ...]) -> str | None:
    pattern = rf"(?im)^\s*(?:{'|'.join(re.escape(lbl) for lbl in labels)})\s*[:\-]\s*(.+?)\s*$"
    match = re.search(pattern, text)
    if match:
        return match.group(1).strip()
    return None


def _split_issue_blocks(text: str) -> list[str]:
    """Split a maintenance report into individual incident/issue blocks."""
    # Match explicit numbered section headers like "Issue #1", "INCIDENT 2:", "Equipment Finding 3"
    splitter = re.compile(
        r"(?im)^(?=(?:issue|incident|finding|entry|fault|work\s*order\s*item)\s*(?:#|no\.?)?\s*\d+\s*[:\-\)])"
    )
    parts = [chunk.strip() for chunk in splitter.split(text) if chunk.strip()]
    if len(parts) > 1:
        # Exclude preamble block if it has no equipment/issue info
        issue_blocks = [
            p
            for p in parts
            if re.search(
                r"(?i)\b(?:equipment|asset|severity|downtime|component|description|root\s*cause)\b",
                p,
            )
        ]
        if issue_blocks:
            return issue_blocks

    # Secondary split: repeated "Equipment ID:" occurrences
    eq_splitter = re.compile(r"(?im)^(?=(?:equipment\s*id|asset\s*id)\s*[:\-])")
    eq_parts = [chunk.strip() for chunk in eq_splitter.split(text) if chunk.strip()]
    if len(eq_parts) > 1:
        return [p for p in eq_parts if re.search(r"(?i)(?:equipment\s*id|asset\s*id)\s*[:\-]", p)]

    return [text.strip()] if text.strip() else []


def _parse_single_issue_block(block: str, fallback_date: date | None) -> ParsedIssueDraft | None:
    equipment_id = _extract_header_field(block, ("Equipment ID", "Asset ID", "Unit ID", "Tag"))
    equipment_name = _extract_header_field(
        block, ("Equipment", "Equipment Name", "Asset", "Machine")
    )
    component = _extract_header_field(block, ("Component", "Subsystem", "Assembly", "Part"))
    issue_title = _extract_header_field(
        block, ("Issue", "Issue Title", "Fault", "Title", "Summary")
    )
    severity_raw = _extract_header_field(block, ("Severity", "Priority", "Criticality"))
    downtime_raw = _extract_header_field(block, ("Downtime", "Downtime Hours", "Outage Duration"))
    date_raw = _extract_header_field(block, ("Incident Date", "Date", "Reported Date"))
    root_cause = _extract_header_field(block, ("Root Cause", "Probable Cause", "Cause"))
    action_taken = _extract_header_field(
        block, ("Action Taken", "Corrective Action", "Resolution", "Repair Action")
    )

    # Multi-line description extraction
    desc_match = re.search(
        r"(?is)(?:Description|Observation|Details|Findings)\s*[:\-]\s*(.+?)"
        r"(?=\n\s*(?:Root Cause|Probable Cause|Action Taken|Corrective Action|Resolution|"
        r"Severity|Downtime|Component|Equipment|Issue\s*#|\Z))",
        block,
    )
    description = re.sub(r"\s+", " ", desc_match.group(1)).strip() if desc_match else ""

    if not description:
        # Fallback: remove header key-value lines or keep concise block text
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        description = " ".join(lines[:6])[:600]

    # Try detecting equipment ID inline (e.g., PMP-101, CMP-204, BLR-03)
    if not equipment_id:
        tag_match = re.search(r"\b([A-Z]{2,5}-\d{2,4}[A-Z]?)\b", block)
        equipment_id = tag_match.group(1) if tag_match else "GEN-001"

    if not equipment_name:
        equipment_name = equipment_id

    if not issue_title:
        first_line = block.splitlines()[0].strip() if block.splitlines() else "Unspecified issue"
        first_line = re.sub(
            r"^(?:issue|incident|finding|entry|fault)\s*(?:#|no\.?)?\s*\d+\s*[:\-\)]?\s*",
            "",
            first_line,
            flags=re.IGNORECASE,
        ).strip()
        issue_title = first_line[:180] if first_line else f"Issue on {equipment_id}"

    # Skip pure cover/metadata blocks with negligible content
    if len(description) < 15 and not equipment_id:
        return None

    return ParsedIssueDraft(
        equipment_id=equipment_id.upper().strip(),
        equipment_name=equipment_name[:160].strip(),
        component=component[:120].strip() if component else None,
        issue_title=issue_title[:220].strip(),
        description=description[:2000],
        root_cause=root_cause[:1000].strip() if root_cause else None,
        action_taken=action_taken[:1000].strip() if action_taken else None,
        severity=_normalize_severity(severity_raw or block),
        downtime_hours=_parse_downtime(downtime_raw),
        reported_date=parse_date_string(date_raw) or fallback_date,
    )


class PDFExtractor:
    """Extracts text, metadata, and draft issue entries from PDF maintenance reports."""

    def extract_from_path(self, pdf_path: Path) -> ExtractedReport:
        file_bytes = pdf_path.read_bytes()
        content_hash = compute_sha256(file_bytes)

        reader = PdfReader(str(pdf_path))
        page_texts: list[str] = []
        for idx, page in enumerate(reader.pages):
            extracted = page.extract_text() or ""
            if extracted.strip():
                page_texts.append(extracted.strip())
            else:
                logger.warning("No selectable text found on page %d of %s", idx + 1, pdf_path.name)

        raw_text = "\n\n".join(page_texts)
        if not raw_text.strip():
            raise ValueError(
                "PDF contains no extractable text. Please upload a text-based PDF report."
            )

        report_date = parse_date_string(
            _extract_header_field(raw_text, ("Report Date", "Date", "Inspection Date"))
        )
        facility = _extract_header_field(raw_text, ("Facility", "Plant", "Site", "Location"))
        technician = _extract_header_field(
            raw_text, ("Technician", "Inspector", "Prepared By", "Engineer")
        )

        blocks = _split_issue_blocks(raw_text)
        issues: list[ParsedIssueDraft] = []
        for block in blocks:
            # Skip document header block if it only holds title/metadata
            if len(blocks) > 1 and not re.search(
                r"(?i)(?:description|observation|fault|root\s*cause)", block
            ):
                continue
            parsed = _parse_single_issue_block(block, fallback_date=report_date)
            if parsed is not None:
                issues.append(parsed)

        if not issues:
            fallback = _parse_single_issue_block(raw_text, fallback_date=report_date)
            if fallback is not None:
                issues.append(fallback)

        return ExtractedReport(
            raw_text=raw_text,
            page_count=len(reader.pages),
            content_hash=content_hash,
            report_date=report_date,
            facility=facility,
            technician=technician,
            issues=issues,
        )
