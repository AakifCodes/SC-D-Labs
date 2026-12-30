"""Database initialization entry point."""
from __future__ import annotations

import logging

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

import app.models  # noqa: F401
from app.database.base import Base
from app.database.seed_data import load_sample_dataset
from app.database.session import SessionLocal
from app.database.session import engine as default_engine
from app.services.auth_service import provision_demo_accounts

logger = logging.getLogger(__name__)


def init_database(target_engine: Engine | None = None, seed_if_empty: bool = True) -> None:
    """Create database tables if absent and optionally seed sample data."""
    eng = target_engine or default_engine
    Base.metadata.create_all(bind=eng)
    db: Session = SessionLocal(bind=eng) if target_engine else SessionLocal()
    try:
        provision_demo_accounts(db)
        if seed_if_empty:
            load_sample_dataset(db, reset=False)
    except Exception:
        db.rollback()
        logger.exception("Failed initializing initial users and sample data.")
        raise
    finally:
        db.close()
