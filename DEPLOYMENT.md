# Deployment Guide — Vercel + Render + Supabase

This repo is configured for a free-tier production split:

- **Frontend (`frontend/`)** → **Vercel** ([frontend/vercel.json](frontend/vercel.json))
- **Backend (`backend/Dockerfile`)** → **Render** ([render.yaml](render.yaml))
- **Database (PostgreSQL)** → **Supabase**

## 1. Supabase (PostgreSQL Database)
1. Create a project (e.g. `maintainai`, region `ap-south-1`).
2. Go to **Connect** → copy the **Session Pooler URI** (port `5432`, IPv4-compatible for Render):
   ```
   postgresql://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require
   ```
   > MaintainAI's backend automatically converts `postgres://` and `postgresql://` URIs to `postgresql+psycopg://` for SQLAlchemy + `psycopg` v3.
3. Because tables in Supabase's `public` schema can be exposed via the Data API, enable Row Level Security (RLS) on all application tables with no public policies so anonymous requests are blocked while FastAPI connects via Postgres:
   ```sql
   ALTER TABLE maintenance_reports ENABLE ROW LEVEL SECURITY;
   ALTER TABLE maintenance_issues ENABLE ROW LEVEL SECURITY;
   ALTER TABLE recurring_clusters ENABLE ROW LEVEL SECURITY;
   ALTER TABLE ml_pipeline_runs ENABLE ROW LEVEL SECURITY;
   ```

## 2. Render (FastAPI + ML Backend)
1. Open [Render Blueprints](https://dashboard.render.com/blueprints) → connect `shabiir139/AI-powered-Maintenance-Report-Automation-System`.
2. Render automatically reads [render.yaml](render.yaml) and provisions `maintainai-backend`.
3. Fill in the prompted environment variables:
   - `DATABASE_URL`: your Supabase Session Pooler URI.
   - `CORS_ORIGINS`: your Vercel frontend URL (e.g. `https://maintainai.vercel.app`).
   - `OPENAI_API_KEY` or `GEMINI_API_KEY` (optional — falls back to deterministic local summarizer if blank).
4. On boot, the container runs `alembic upgrade head` automatically and serves on Render's `$PORT` with health check `/api/v1/health`.

> Note: Render free instances sleep after 15 minutes of inactivity and use an ephemeral filesystem (PDFs and local `joblib` artifacts reset on redeploy; Postgres data in Supabase persists).

## 3. Vercel (React + Vite Frontend)
1. Set **Root Directory** to `frontend`.
2. Vercel detects [frontend/vercel.json](frontend/vercel.json) (`npm ci`, `npm run build`, output `dist`, SPA rewrites, security headers).
3. Add Environment Variable:
   - `VITE_API_BASE_URL` = `https://<your-render-service>.onrender.com/api/v1`
4. Redeploy Vercel after setting `VITE_API_BASE_URL`.
