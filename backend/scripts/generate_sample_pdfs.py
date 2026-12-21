"""Generate realistic industrial maintenance PDF reports for demo & CI ML benchmarks."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

SAMPLE_REPORTS: list[dict[str, Any]] = [
    {
        "filename": "2026-07_plant_a_pump_house.pdf",
        "title": "Monthly Maintenance Inspection Report",
        "report_date": "2026-07-14",
        "facility": "Plant A - North Pump House",
        "technician": "R. Patel",
        "issues": [
            {
                "equipment_id": "PMP-101",
                "equipment_name": "Centrifugal Transfer Pump 101",
                "component": "Drive-End Ball Bearing",
                "issue_title": "Elevated bearing vibration and spalling noise",
                "severity": "High",
                "downtime": "4.5 hours",
                "description": (
                    "Measured high radial vibration on the drive-end ball bearing housing during "
                    "routine route check. Grease sample showed metallic wear debris consistent "
                    "with bearing raceway spalling and inadequate lubrication."
                ),
                "root_cause": "Extended lubrication interval and minor shaft misalignment.",
                "action_taken": (
                    "Replaced bearing assembly, flushed housing, and performed laser alignment."
                ),
            },
            {
                "equipment_id": "PMP-102",
                "equipment_name": "Centrifugal Transfer Pump 102",
                "component": "Mechanical Seal",
                "issue_title": "Intermittent mechanical seal fluid leak",
                "severity": "Medium",
                "downtime": "2.5 hours",
                "description": (
                    "Observed steady coolant seepage beneath the mechanical seal face during "
                    "peak discharge pressure. Secondary gasket showed swelling and thermal wear."
                ),
                "root_cause": (
                    "Elastomer degradation from thermal cycling and transient dry running."
                ),
                "action_taken": (
                    "Installed replacement mechanical seal kit and pressure tested line."
                ),
            },
        ],
    },
    {
        "filename": "2026-08_plant_a_compressor_line.pdf",
        "title": "Preventive & Corrective Maintenance Report",
        "report_date": "2026-08-09",
        "facility": "Plant A - Compressor Bay",
        "technician": "M. Chen",
        "issues": [
            {
                "equipment_id": "CMP-204",
                "equipment_name": "Rotary Screw Compressor 204",
                "component": "Oil Cooler Radiator",
                "issue_title": "Compressor overheating alarm under full load",
                "severity": "Critical",
                "downtime": "6.0 hours",
                "description": (
                    "Unit tripped on high discharge temperature at 112 C during afternoon shift. "
                    "Heat exchanger cooling fins were fouled with airborne dust and oil mist."
                ),
                "root_cause": "Blocked cooling airflow and overdue heat exchanger cleaning.",
                "action_taken": (
                    "Chemically cleaned cooler fins, verified fan belt, reset thermal cutout."
                ),
            },
            {
                "equipment_id": "PMP-103",
                "equipment_name": "Booster Pump 103",
                "component": "Drive-End Bearing",
                "issue_title": "Excessive bearing vibration and housing heat",
                "severity": "High",
                "downtime": "3.5 hours",
                "description": (
                    "High frequency bearing vibration detected on booster pump drive-end bearing. "
                    "Inspection revealed dry grease cavity and early pitting on bearing raceway."
                ),
                "root_cause": "Lubrication starvation from blocked automatic grease line.",
                "action_taken": (
                    "Replaced bearing, cleared grease feeder tube, re-verified alignment."
                ),
            },
        ],
    },
    {
        "filename": "2026-09_plant_b_hvac_utilities.pdf",
        "title": "Utilities & Rotating Equipment Fault Log",
        "report_date": "2026-09-18",
        "facility": "Plant B - Utilities Wing",
        "technician": "S. Rodriguez",
        "issues": [
            {
                "equipment_id": "PMP-201",
                "equipment_name": "Chilled Water Pump 201",
                "component": "Mechanical Seal",
                "issue_title": "Mechanical seal leakage at pump shaft",
                "severity": "High",
                "downtime": "4.0 hours",
                "description": (
                    "Active dripping leak found at chilled water pump mechanical seal packing. "
                    "Seal face scoring indicates debris contamination and minor pressure spikes."
                ),
                "root_cause": "Worn mechanical seal gasket and debris in seal flush line.",
                "action_taken": "Swapped mechanical seal cartridge and flushed strainer.",
            },
            {
                "equipment_id": "AHU-305",
                "equipment_name": "Air Handling Unit 305",
                "component": "Variable Frequency Drive",
                "issue_title": "VFD overcurrent trip and loose terminal block",
                "severity": "Medium",
                "downtime": "2.0 hours",
                "description": (
                    "Electrical fault caused intermittent blower shutdown. Thermography scan "
                    "highlighted hot wiring terminal lug and voltage imbalance on phase B."
                ),
                "root_cause": "Loose electrical termination causing localized resistance heating.",
                "action_taken": (
                    "Re-torqued breaker lugs, trimmed oxidized wire end, cleared VFD fault."
                ),
            },
        ],
    },
    {
        "filename": "2026-10_plant_a_production_line.pdf",
        "title": "Unplanned Downtime Investigation Report",
        "report_date": "2026-10-22",
        "facility": "Plant A - Line 2",
        "technician": "K. Verma",
        "issues": [
            {
                "equipment_id": "CMP-205",
                "equipment_name": "Auxiliary Air Compressor 205",
                "component": "Cooling Heat Exchanger",
                "issue_title": "Repeated overheating shutdown on discharge stage",
                "severity": "Critical",
                "downtime": "5.5 hours",
                "description": (
                    "Compressor hit a high temperature trip after 4 hours of continuous load. "
                    "Thermal camera confirmed restricted airflow across fouled oil cooler core."
                ),
                "root_cause": "Fouled heat exchanger fins and reduced cooling fan efficiency.",
                "action_taken": (
                    "Degreased cooling core, replaced clogged intake filter, ran load test."
                ),
            },
            {
                "equipment_id": "PMP-101",
                "equipment_name": "Centrifugal Transfer Pump 101",
                "component": "Mechanical Seal Assembly",
                "issue_title": "Mechanical seal leak recurrence on transfer line",
                "severity": "High",
                "downtime": "3.0 hours",
                "description": (
                    "Second seal leak incident noted on transfer pump housing. Fluid dripping "
                    "from mechanical seal face during startup ramp caused containment alarm."
                ),
                "root_cause": "Thermal shock during rapid restart and worn elastomer o-ring.",
                "action_taken": (
                    "Replaced o-ring and mechanical seal, added slow-ramp startup note."
                ),
            },
        ],
    },
    {
        "filename": "2026-11_plant_b_reliability_audit.pdf",
        "title": "Reliability Engineering Audit Report",
        "report_date": "2026-11-11",
        "facility": "Plant B - Main Hall",
        "technician": "E. Lindqvist",
        "issues": [
            {
                "equipment_id": "FAN-402",
                "equipment_name": "Exhaust Blower Fan 402",
                "component": "Pillow Block Bearing",
                "issue_title": "Bearing vibration spike and lubrication breakdown",
                "severity": "High",
                "downtime": "3.0 hours",
                "description": (
                    "Vibration analyzer flagged elevated bearing harmonics on exhaust fan pillow "
                    "block bearing. Grease sample confirmed degraded lubricant and raceway wear."
                ),
                "root_cause": "Lubrication fatigue and unbalance from dust buildup on impeller.",
                "action_taken": (
                    "Replaced pillow block bearing, balanced impeller, updated grease schedule."
                ),
            },
            {
                "equipment_id": "PNL-110",
                "equipment_name": "Control Panel MCC-110",
                "component": "Motor Starter Relay",
                "issue_title": "Electrical fault in starter relay and breaker trip",
                "severity": "Medium",
                "downtime": "1.5 hours",
                "description": (
                    "Intermittent breaker tripping interrupted conveyor start sequence. Inspection "
                    "revealed pitted relay contacts and elevated terminal voltage drop."
                ),
                "root_cause": "Arcing wear on aging starter relay and loose wiring lug.",
                "action_taken": (
                    "Replaced relay module, tightened terminal screws, checked insulation."
                ),
            },
        ],
    },
]


def _build_pdf(report: dict[str, Any], output_path: Path) -> None:
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontSize=16,
        spaceAfter=10,
    )
    meta_style = ParagraphStyle(
        "MetaLine",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
    )
    heading_style = ParagraphStyle(
        "IssueHeading",
        parent=styles["Heading2"],
        fontSize=12,
        spaceBefore=12,
        spaceAfter=4,
    )

    story: list[Any] = [
        Paragraph(report["title"], title_style),
        Paragraph(f"Report Date: {report['report_date']}", meta_style),
        Paragraph(f"Facility: {report['facility']}", meta_style),
        Paragraph(f"Technician: {report['technician']}", meta_style),
        Spacer(1, 0.2 * inch),
    ]

    for idx, issue in enumerate(report["issues"], start=1):
        story.append(Paragraph(f"Issue #{idx}", heading_style))
        for label, value in (
            ("Equipment ID", issue["equipment_id"]),
            ("Equipment Name", issue["equipment_name"]),
            ("Component", issue["component"]),
            ("Issue Title", issue["issue_title"]),
            ("Severity", issue["severity"]),
            ("Downtime", issue["downtime"]),
            ("Description", issue["description"]),
            ("Root Cause", issue["root_cause"]),
            ("Action Taken", issue["action_taken"]),
        ):
            story.append(Paragraph(f"{label}: {value}", meta_style))
        story.append(Spacer(1, 0.14 * inch))

    doc.build(story)


def generate_all(output_dir: Path) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    generated: list[Path] = []
    for report in SAMPLE_REPORTS:
        out_path = output_dir / report["filename"]
        _build_pdf(report, out_path)
        generated.append(out_path)
    return generated


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate sample maintenance PDF reports.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("../sample_reports"),
        help="Target directory for generated PDFs",
    )
    args = parser.parse_args()
    paths = generate_all(args.output_dir)
    for p in paths:
        print(f"Generated {p}")


if __name__ == "__main__":
    main()
