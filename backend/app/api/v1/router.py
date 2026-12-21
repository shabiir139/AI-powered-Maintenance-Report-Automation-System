"""Aggregated v1 API router."""

from fastapi import APIRouter

from app.api.v1 import health, insights, ml, reports

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(reports.router)
api_router.include_router(insights.router)
api_router.include_router(ml.router)
