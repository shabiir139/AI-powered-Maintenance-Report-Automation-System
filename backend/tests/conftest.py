"""Pytest fixtures providing isolated DB, temp storage, and generated PDF bytes."""

from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path

os.environ.setdefault("APP_ENV", "test")

import pytest
from fastapi.testclient import TestClient
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.core.database import Base, get_db
from app.main import create_app


def make_test_pdf(path: Path, lines: list[str]) -> bytes:
    """Create a minimal text-based PDF for testing extraction & upload endpoints."""
    c = canvas.Canvas(str(path), pagesize=letter)
    y = 750
    for line in lines:
        c.drawString(50, y, line)
        y -= 16
        if y < 60:
            c.showPage()
            y = 750
    c.save()
    return path.read_bytes()


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    settings = Settings(
        app_env="test",
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        upload_dir=tmp_path / "uploads",
        ml_artifact_dir=tmp_path / "ml_artifacts",
        llm_provider="local_fallback",
    )
    settings.ensure_directories()
    return settings


@pytest.fixture()
def db_session(test_settings: Settings) -> Generator[Session, None, None]:
    engine = create_engine(
        test_settings.database_url,
        connect_args={"check_same_thread": False},
    )
    from app.models import maintenance  # noqa: F401

    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with session_factory() as session:
        yield session
    engine.dispose()


@pytest.fixture()
def client(
    test_settings: Settings,
    db_session: Session,
) -> Generator[TestClient, None, None]:
    app = create_app()

    def override_db() -> Generator[Session, None, None]:
        yield db_session

    def override_settings() -> Settings:
        return test_settings

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_settings] = override_settings

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def sample_pdf_bytes(tmp_path: Path) -> bytes:
    pdf_path = tmp_path / "pump_report.pdf"
    return make_test_pdf(
        pdf_path,
        [
            "Monthly Maintenance Inspection Report",
            "Report Date: 2026-10-15",
            "Facility: Plant A - Pump Room",
            "Technician: Alex Morgan",
            "Issue #1",
            "Equipment ID: PMP-101",
            "Equipment Name: Centrifugal Pump 101",
            "Component: Drive Bearing",
            "Issue Title: Excessive bearing vibration and wear",
            "Severity: High",
            "Downtime: 4.5 hours",
            "Description: Elevated bearing vibration detected on pump housing due to worn grease.",
            "Root Cause: Insufficient lubrication interval.",
            "Action Taken: Replaced bearing and aligned shaft.",
        ],
    )
