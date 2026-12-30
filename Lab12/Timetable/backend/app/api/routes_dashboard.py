"""Dashboard and health endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.services.dashboard_service import DashboardService

router = APIRouter(tags=["Dashboard"])


@router.get("/health")
def health_check() -> dict:
    s = get_settings()
    return {"status": "ok", "app": s.app_name, "version": s.app_version}


@router.get("/dashboard")
def get_dashboard(db: Session = Depends(get_db)) -> dict:
    return DashboardService(db).get_summary()
