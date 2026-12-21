# MaintainAI — AI-Powered Maintenance Report Automation System

Engineers spend hours manually reading maintenance PDFs to spot recurring equipment failures. **MaintainAI** automates the entire pipeline: upload PDF reports, extract structured fault data in Python, summarize risks with an LLM, cluster recurring problems with an evaluated ML pipeline, persist everything in PostgreSQL, and explore insights in a React dashboard or Power BI.

## Architecture

```mermaid
flowchart LR
    PDF["PDF Reports"] --> API["FastAPI Backend"]
    API --> Extract["PDF Extractor (pypdf)"]
    Extract --> LLM["LLM Summarizer<br/>(OpenAI / Gemini / Fallback)"]
    LLM --> DB[("PostgreSQL 16")]
    DB --> ML["ML Pipeline<br/>(TF-IDF + Agglomerative Clustering)"]
    ML --> Artifacts["Versioned Artifacts & Drift Metrics"]
    ML --> DB
    DB --> Analytics["Pandas Analytics Service"]
    Analytics --> UI["React + Recharts Dashboard"]
    Analytics --> PBI["Power BI CSV / Direct SQL"]
```

## Key Features
- **Automated PDF Ingestion** — SHA-256 deduplication, metadata extraction (facility, date, technician), and multi-issue parsing.
- **Pluggable LLM Summarization** — Supports **OpenAI** (`gpt-4o-mini`), **Google Gemini** (`gemini-2.0-flash`), or a deterministic domain-aware **local fallback** so the system runs end-to-end even without API keys.
- **Reproducible ML Pipeline** — `TF-IDF` + `AgglomerativeClustering` groups semantically similar faults across different asset tags, classifies standardized failure modes, computes silhouette score, detects concept/vocabulary drift, and saves versioned artifacts (`joblib` + `metrics.json`).
- **PostgreSQL + Alembic** — Clean relational schema (`maintenance_reports`, `maintenance_issues`, `recurring_clusters`, `ml_pipeline_runs`) with tested up/down migrations.
- **Pandas Analytics & Power BI Export** — KPI computation (MTTR, recurrence rate, downtime cost, Pareto breakdown) plus a flat CSV Web Connector endpoint (`/api/v1/insights/export/powerbi`), Power Query template, and DAX measures.
- **React + TypeScript Dashboard** — Executive overview, drag-and-drop PDF upload, searchable report drawer, recurring problem cards with root-cause hypotheses, and an ML Pipeline monitoring view.
- **CI/CD & MLOps Workflows** — GitHub Actions pipelines for linting, typechecking, Alembic migration verification on PostgreSQL 16, pytest coverage gates, scheduled ML retraining with drift gates, and GHCR container publishing.

## Quickstart (Docker — Recommended)

```bash
cp .env.example .env
# Optional: add OPENAI_API_KEY or GEMINI_API_KEY in .env
docker compose up --build
```

- **Dashboard**: http://localhost:3000
- **API Docs (Swagger)**: http://localhost:8000/docs
- **Power BI CSV Export**: http://localhost:8000/api/v1/insights/export/powerbi

## Local Development (Without Docker)

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

> Defaults to local SQLite (`./data/maintainai.db`) if `DATABASE_URL` is unset. Set `DATABASE_URL=postgresql+psycopg://...` for PostgreSQL.

### 2. Generate Sample PDFs & Run ML Pipeline
```bash
cd backend
python scripts/generate_sample_pdfs.py --output-dir ../sample_reports
python -m app.ml.pipeline
```
Upload the generated PDFs from `sample_reports/` through the dashboard UI (or `POST /api/v1/reports/upload`) to see recurring clusters populate automatically.

### 3. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/health` | Liveness and database health check |
| `POST` | `/api/v1/reports/upload` | Upload PDF, extract, summarize, store, and cluster |
| `GET` | `/api/v1/reports` | List reports (`?severity=`, `?search=`) |
| `GET` | `/api/v1/reports/{id}` | Detailed AI summary and extracted issues |
| `GET` | `/api/v1/reports/{id}/file` | Stream original PDF |
| `DELETE` | `/api/v1/reports/{id}` | Delete report and refresh clusters |
| `GET` | `/api/v1/insights/summary` | KPIs, severity mix, failure Pareto, top assets |
| `GET` | `/api/v1/insights/trends` | Monthly issue and downtime trends |
| `GET` | `/api/v1/insights/equipment` | Equipment reliability scorecard |
| `GET` | `/api/v1/insights/recurring` | ML-discovered recurring problem clusters |
| `GET` | `/api/v1/insights/export/powerbi` | Flat CSV dataset for Power BI |
| `POST` | `/api/v1/ml/retrain` | Trigger ML clustering & drift check |
| `GET` | `/api/v1/ml/runs` | ML execution history and metrics |

## CI/CD & ML Workflows

| Workflow | Purpose |
|----------|---------|
| `.github/workflows/ci.yml` | Ruff lint/format, Mypy typecheck, Alembic up/down on PostgreSQL 16, pytest coverage gate (`>=70%`), ESLint, TypeScript check, Vite build, and Docker image build verification. |
| `.github/workflows/ml-pipeline.yml` | Scheduled weekly & push-triggered ML retraining on benchmark PDFs, enforcing silhouette and recurring-cluster quality gates and uploading versioned artifacts. |
| `.github/workflows/cd.yml` | Multi-service container build and publish to GitHub Container Registry (`ghcr.io`) on `main` pushes and version tags. |

## Power BI Setup
See [powerbi/README.md](powerbi/README.md) for the Power Query M script and ready-to-paste DAX measures.
