"""Settings and Demo scenario endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai import AIProviderFactory
from app.core.config import get_settings, get_user_data_dir
from app.database.session import get_db
from app.repositories import SettingsRepository
from app.schemas import SettingUpdate
from app.services.demo_service import DemoService

router = APIRouter(tags=["Settings & Demo"])


@router.get("/settings")
def get_app_settings(db: Session = Depends(get_db)) -> dict:
    s = get_settings()
    rows = SettingsRepository(db).list_all()
    return {
        "application": {
            "name": s.app_name,
            "version": s.app_version,
            "environment": s.app_env,
            "database_url": s.resolved_database_url,
            "data_directory": str(get_user_data_dir()),
            "default_strategy": s.default_optimization_strategy,
            "solver_time_limit_seconds": s.solver_time_limit_seconds,
        },
        "ai": AIProviderFactory.get_status(s),
        "custom_settings": [
            {"key": r.key, "value": r.value, "description": r.description, "updated_at": r.updated_at}
            for r in rows
        ],
    }


@router.put("/settings/{key}")
def update_setting(key: str, payload: SettingUpdate, db: Session = Depends(get_db)) -> dict:
    rec = SettingsRepository(db).upsert(key, payload.value, payload.description)
    db.commit()
    return {"key": rec.key, "value": rec.value, "description": rec.description, "updated_at": rec.updated_at}


@router.post("/demo/reset")
def reset_demo_data(db: Session = Depends(get_db)) -> dict:
    return DemoService(db).reset_sample_data()


@router.post("/demo/conflict-scenario")
def create_conflict_demo(db: Session = Depends(get_db)) -> dict:
    return DemoService(db).create_conflict_demo_version()
