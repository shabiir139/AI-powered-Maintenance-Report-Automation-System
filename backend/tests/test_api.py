"""Integration tests for FastAPI endpoints."""

from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_upload_deduplicate_inspect_export_and_delete(
    client: TestClient,
    sample_pdf_bytes: bytes,
) -> None:
    # Upload first time
    upload = client.post(
        "/api/v1/reports/upload",
        files={"file": ("pump_report.pdf", sample_pdf_bytes, "application/pdf")},
    )
    assert upload.status_code == 201
    payload = upload.json()
    assert payload["duplicate"] is False
    report_id = payload["report"]["id"]
    assert payload["report"]["issue_count"] == 1
    assert payload["ml_run_version"] is not None

    # Upload identical file -> idempotent deduplication
    dup = client.post(
        "/api/v1/reports/upload",
        files={"file": ("pump_report.pdf", sample_pdf_bytes, "application/pdf")},
    )
    assert dup.status_code == 201
    assert dup.json()["duplicate"] is True
    assert dup.json()["report"]["id"] == report_id

    # Summary & trends
    summary = client.get("/api/v1/insights/summary")
    assert summary.status_code == 200
    assert summary.json()["total_reports"] == 1
    assert summary.json()["total_issues"] == 1
    assert summary.json()["total_downtime_hours"] == 4.5

    # Equipment & Power BI CSV export
    eq = client.get("/api/v1/insights/equipment")
    assert eq.status_code == 200
    assert eq.json()[0]["equipment_id"] == "PMP-101"

    csv_res = client.get("/api/v1/insights/export/powerbi")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "PMP-101" in csv_res.text

    # ML runs endpoint
    runs = client.get("/api/v1/ml/runs")
    assert runs.status_code == 200
    assert len(runs.json()) >= 1

    # Delete report
    delete_res = client.delete(f"/api/v1/reports/{report_id}")
    assert delete_res.status_code == 204
    assert client.get(f"/api/v1/reports/{report_id}").status_code == 404


def test_rejects_non_pdf_upload(client: TestClient) -> None:
    res = client.post(
        "/api/v1/reports/upload",
        files={"file": ("notes.txt", b"not a pdf", "text/plain")},
    )
    assert res.status_code == 400
