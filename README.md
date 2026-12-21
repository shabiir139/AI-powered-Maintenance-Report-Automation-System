# MaintainAI — AI-Powered Maintenance Report Automation System

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Vercel-000000?logo=vercel&logoColor=white)](https://maintainai-frontend-delta.vercel.app)
[![Backend API](https://img.shields.io/badge/API-Render%20FastAPI-46E3B7?logo=render&logoColor=000000)](https://maintainai-backend-qcd8.onrender.com/docs)
[![Database](https://img.shields.io/badge/Database-Supabase%20PostgreSQL-3FCF8E?logo=supabase&logoColor=white)](https://supabase.com)
[![CI](https://img.shields.io/github/actions/workflow/status/shabiir139/AI-powered-Maintenance-Report-Automation-System/ci.yml?branch=main&label=CI)](https://github.com/shabiir139/AI-powered-Maintenance-Report-Automation-System/actions/workflows/ci.yml)
[![ML Pipeline](https://img.shields.io/github/actions/workflow/status/shabiir139/AI-powered-Maintenance-Report-Automation-System/ml-pipeline.yml?branch=main&label=ML%20Pipeline)](https://github.com/shabiir139/AI-powered-Maintenance-Report-Automation-System/actions/workflows/ml-pipeline.yml)

> **Turn unstructured maintenance PDFs into executive AI summaries, recurring failure clusters, and interactive reliability dashboards — automatically.**

---

## Live Links

| Service | URL | Host |
|---------|-----|------|
| **React Dashboard** | https://maintainai-frontend-delta.vercel.app | Vercel |
| **API Docs (Swagger UI)** | https://maintainai-backend-qcd8.onrender.com/docs | Render |
| **Health Check** | https://maintainai-backend-qcd8.onrender.com/api/v1/health | Render |
| **Power BI CSV Export** | https://maintainai-backend-qcd8.onrender.com/api/v1/insights/export/powerbi | Render |
| **PostgreSQL Database** | Managed Postgres 17 (RLS enabled) | Supabase |

> **First visit tip:** The Render backend runs on the free tier, so if it has been idle for 15+ minutes the first request can take ~30–50 seconds to wake up. Subsequent requests are fast.

---

## The Problem & Solution

- **The Problem:** Maintenance engineers receive dozens of PDF inspection reports every month and have to read through them manually to spot repeat breakdowns across machines.
- **The Solution:** MaintainAI automates the entire workflow end-to-end:
  1. **Upload** maintenance reports (`.pdf`) via the dashboard or API.
  2. **Extract** structured equipment details (asset ID, severity, downtime, root cause, technician, date) using Python (`pypdf`).
  3. **Summarize** risks and recommended actions using an LLM (**OpenAI**, **Google Gemini**, or a built-in deterministic fallback when no API key is set).
  4. **Detect recurring problems** across *different* machines using an ML clustering pipeline (`TF-IDF` + `AgglomerativeClustering`).
  5. **Store everything** cleanly in **PostgreSQL** (with Alembic migrations & Supabase Row Level Security).
  6. **Visualize insights** in a **React + Recharts** dashboard — and export flat CSV data directly into **Power BI**.

---

## Architecture

```mermaid
flowchart LR
    User["Engineer / Browser"] --> UI["React + Vite Dashboard<br/>(Vercel)"]
    UI --> API["FastAPI Backend<br/>(Render Docker)"]
    API --> PDF["1. PDF Extractor<br/>(pypdf + SHA-256 dedup)"]
    PDF --> LLM["2. LLM Summarizer<br/>(OpenAI / Gemini / Fallback)"]
    LLM --> DB[("PostgreSQL 17<br/>(Supabase)")]
    DB --> ML["3. ML Clustering Pipeline<br/>(TF-IDF + Cosine Similarity)"]
    ML --> Artifacts["Versioned Artifacts &<br/>Drift Metrics (.joblib / .json)"]
    ML --> DB
    DB --> Pandas["4. Pandas Analytics<br/>(KPIs, MTTR, Trends, Pareto)"]
    Pandas --> UI
    Pandas --> PBI["Power BI Desktop<br/>(Live Web CSV / DAX)"]
```

---

## How It Works (In Simple Terms)

| Step | What Happens | Where It Lives |
|------|--------------|----------------|
| **1. Upload & Deduplicate** | Checks the file is a valid PDF and hashes it with SHA-256 so uploading the same PDF twice never creates duplicate records. | [`backend/app/api/v1/reports.py`](backend/app/api/v1/reports.py) |
| **2. Extract Text & Fields** | Reads text from every page and splits the report into individual equipment issues (Asset ID, severity, downtime, description, root cause). | [`backend/app/services/pdf_extractor.py`](backend/app/services/pdf_extractor.py) |
| **3. AI Summarization** | Sends extracted issues to OpenAI or Gemini for a structured JSON summary and recommended actions. If no API key is set (or the API call fails), a smart rule-based fallback handles it automatically. | [`backend/app/services/llm_summarizer.py`](backend/app/services/llm_summarizer.py) |
| **4. Recurring Issue ML Pipeline** | Removes asset serial tags (like `PMP-101`) so similar problems on *different* machines can match, converts text into math vectors (`TF-IDF`), and groups similar failures together (`AgglomerativeClustering`). | [`backend/app/ml/`](backend/app/ml/) |
| **5. Analytics & Reporting** | Uses **Pandas** to compute MTTR (Mean Time To Repair), total downtime, estimated cost, recurrence rate %, monthly trends, and failure mode Pareto charts. | [`backend/app/services/analytics.py`](backend/app/services/analytics.py) |
| **6. Dashboard & BI** | Displays interactive charts, searchable report drawer, recurring issue cards, and ML drift status — plus a one-click CSV feed for Power BI. | [`frontend/src/`](frontend/src/) & [`powerbi/`](powerbi/) |

---

## Understanding the ML Pipeline & Metrics

You don't need an ML degree to read the **ML Pipeline** tab in the dashboard:

- **TF-IDF (`TfidfVectorizer`)** — Turns maintenance descriptions into weighted keyword numbers so words like *"bearing"*, *"vibration"*, and *"spalling"* matter more than filler words like *"the"* or *"checked"*.
- **Agglomerative Clustering** — Automatically groups similar incident reports together without needing to guess the number of clusters in advance.
- **Silhouette Score** *(−1 to +1)* — Measures how cleanly separated the groups are. Higher means clearer recurring patterns.
- **Drift Detection** — Flags a warning if cluster separation drops below threshold, too many isolated (unmatched) fault types appear, or vocabulary suddenly spikes (>60% shift).
- **Versioned Artifacts** — Every run saves its trained vectorizer (`.joblib`) and quality report (`metrics.json`) with a timestamped model version (`cluster-YYYYMMDDTHHMMSSZ`).

---

## Project Structure

```text
AI-powered Maintenance Report Automation System/
├── .github/workflows/
│   ├── ci.yml                # Lint, format, typecheck, Alembic, pytest, Vite & Docker checks
│   ├── ml-pipeline.yml       # Scheduled weekly ML retraining + quality/drift gates
│   └── cd.yml                # Build & publish Docker images to GitHub Container Registry
├── backend/
│   ├── alembic/              # Database schema migrations (0001_initial)
│   ├── app/
│   │   ├── api/v1/           # FastAPI routes: health, reports, insights, ml
│   │   ├── core/             # Settings (.env), DB session, logging
│   │   ├── ml/               # Preprocessing, clustering, evaluation, CLI pipeline
│   │   ├── models/           # SQLAlchemy 2.0 ORM tables
│   │   ├── schemas/          # Pydantic v2 request/response schemas
│   │   └── services/         # PDF extractor, LLM summarizer, Pandas analytics, runner
│   ├── scripts/              # Sample PDF report generator
│   ├── tests/                # Unit & integration pytest suite
│   ├── Dockerfile            # Production container (Render/Docker)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/              # Typed fetch client
│   │   ├── components/       # Layout, charts, KPI cards, upload modal, report drawer
│   │   ├── pages/            # Overview, Reports, Recurring Issues, ML Pipeline
│   │   └── types/            # TypeScript domain interfaces
│   ├── vercel.json           # Vercel Vite build, SPA rewrites, security headers
│   └── Dockerfile
├── powerbi/                  # Power Query template, DAX measures & setup guide
├── sample_reports/           # 5 realistic PDF reports to try immediately
├── docker-compose.yml        # Local full-stack setup (Postgres + FastAPI + React)
├── render.yaml               # Render Blueprint for backend deployment
├── DEPLOYMENT.md             # Step-by-step cloud deployment guide
└── Makefile                  # Shortcut commands for dev, test, lint, ML runs
```

---

## Try It in 2 Minutes

1. Open the live dashboard: **https://maintainai-frontend-delta.vercel.app**
2. Download or pick any PDF from [`sample_reports/`](sample_reports/) (5 realistic industrial plant reports with recurring bearing, seal, overheating, and electrical faults).
3. Click **Upload PDF** in the top-right corner.
4. Watch the dashboard automatically update:
   - **Overview**: KPIs, monthly trend line, severity donut, failure mode Pareto, top assets by downtime.
   - **Reports**: Click any row to read the AI summary, recommended actions, and extracted fault breakdown.
   - **Recurring Issues**: See which problems repeat across different equipment and their probable root causes.
   - **ML Pipeline**: Inspect the active model version, silhouette score, drift status, and execution history.

---

## Run Locally

### Option 1: Docker (Easiest — Includes PostgreSQL 16)
```bash
cp .env.example .env
# Optional: add OPENAI_API_KEY or GEMINI_API_KEY in .env
docker compose up --build
```
- Dashboard: http://localhost:3000
- API Docs: http://localhost:8000/docs

### Option 2: Manual Setup (SQLite Fallback, No Docker Needed)

**Terminal 1 — Backend**
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

**Terminal 2 — Frontend**
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173.

**Optional — Regenerate Sample PDFs or Run the ML Pipeline CLI**
```bash
cd backend
python scripts/generate_sample_pdfs.py --output-dir ../sample_reports
python -m app.ml.pipeline
```

---

## Environment Variables

Copy [`.env.example`](.env.example) to `.env` for local runs. In production, configure these directly in your host's dashboard (never commit secrets).

| Variable | Required | Purpose |
|----------|----------|---------|
| `DATABASE_URL` | Yes (prod) | Postgres URI (auto-converts `postgres://` / `postgresql://` for `psycopg` v3). Defaults to local SQLite if unset. |
| `CORS_ORIGINS` | Yes (prod) | Comma-separated allowed frontend URLs (e.g. your Vercel domain, no trailing slash). |
| `LLM_PROVIDER` | No | `auto` (default), `openai`, `gemini`, or `local_fallback`. |
| `OPENAI_API_KEY` | No | Enables OpenAI summaries (`gpt-4o-mini` by default). |
| `GEMINI_API_KEY` | No | Enables Google Gemini summaries (`gemini-2.0-flash` by default). |
| `VITE_API_BASE_URL` | Yes (prod) | Backend API base URL baked into the React build (e.g. `https://<backend>/api/v1`). |

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/v1/health` | Liveness & database connectivity check |
| `POST` | `/api/v1/reports/upload` | Upload PDF → extract → summarize → store → cluster |
| `GET` | `/api/v1/reports` | List reports (supports `?severity=` and `?search=`) |
| `GET` | `/api/v1/reports/{id}` | Full report details, AI summary & extracted issues |
| `GET` | `/api/v1/reports/{id}/file` | Download/stream the original PDF |
| `DELETE` | `/api/v1/reports/{id}` | Delete report & re-run clustering |
| `GET` | `/api/v1/insights/summary` | KPIs, severity mix, failure Pareto & top equipment |
| `GET` | `/api/v1/insights/trends` | Monthly incident & downtime series |
| `GET` | `/api/v1/insights/equipment` | Per-equipment reliability scorecard |
| `GET` | `/api/v1/insights/recurring` | ML-discovered recurring problem clusters |
| `GET` | `/api/v1/insights/export/powerbi` | Flat CSV feed for Power BI Desktop |
| `POST` | `/api/v1/ml/retrain` | Manually trigger ML clustering & drift check |
| `GET` | `/api/v1/ml/runs` | History of ML pipeline runs and metrics |

---

## CI/CD & Quality Checks

| Workflow | Trigger | What It Checks |
|----------|---------|----------------|
| [`ci.yml`](.github/workflows/ci.yml) | Every push / PR to `main` | Ruff lint & format, Mypy strict typecheck, Alembic `upgrade -> downgrade -> upgrade` on PostgreSQL 16, pytest (`>=70%` coverage), ESLint, `tsc --noEmit`, Vite build, Docker image build check |
| [`ml-pipeline.yml`](.github/workflows/ml-pipeline.yml) | Weekly (Mon 02:00 UTC), manual, or ML code changes | Generates benchmark PDFs, runs clustering & drift pipeline, enforces recurring-cluster & silhouette quality gates, uploads versioned artifacts |
| [`cd.yml`](.github/workflows/cd.yml) | Push to `main` or `v*` tag | Builds & publishes `backend` and `frontend` container images to `ghcr.io` |

Run checks locally anytime:
```bash
cd backend && ruff check app tests scripts && mypy app && pytest --cov=app
cd frontend && npm run lint && npm run typecheck && npm run build
```

---

## Power BI Integration

Connect **Power BI Desktop** directly to the live CSV feed (`https://maintainai-backend-qcd8.onrender.com/api/v1/insights/export/powerbi`) or directly to PostgreSQL. Ready-to-paste Power Query M scripts and DAX measures (`MTTR`, `Recurrence Rate %`, `Downtime Cost`) live in [`powerbi/README.md`](powerbi/README.md).

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons |
| **Backend** | Python 3.12+, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, `pypdf`, HTTPX |
| **AI & ML** | OpenAI API / Google Gemini API (+ local fallback), scikit-learn (`TF-IDF`, `AgglomerativeClustering`), Joblib |
| **Data & BI** | Pandas, NumPy, Power BI (Web CSV Connector + DAX) |
| **Database** | PostgreSQL 17 (Supabase) / SQLite for local dev |
| **DevOps** | Docker, Docker Compose, GitHub Actions CI/CD/MLOps, Ruff, Mypy, Pytest, ESLint |
| **Hosting** | Vercel (Frontend), Render (Backend), Supabase (Database) |

---

## Security & Deployment Notes

- **Supabase RLS Enabled:** Row Level Security is enabled on all 5 tables in `public` with no anonymous policies, blocking public REST access while FastAPI connects directly over Postgres.
- **No Secrets in Git:** API keys and database URLs are injected solely via environment variables.
- **Free-Tier Behavior:** Render free instances sleep after idle periods and use an ephemeral filesystem — database records persist permanently in Supabase, while uploaded raw PDFs/local `.joblib` files reset on container restart.

See [`DEPLOYMENT.md`](DEPLOYMENT.md) for the full cloud deployment guide.

---

## Author

Built by **Shabbir** ([@shabiir139](https://github.com/shabiir139)).
