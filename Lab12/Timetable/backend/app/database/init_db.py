"""Database initialization entry point."""
from __future__ import annotations

import logging

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

import app.models
from app.database.base import Base
from app.database.seed_data import load_sample_dataset
from app.database.session import SessionLocal
from app.database.session import engine as default_engine

logger = logging.getLogger(__name__)


def init_database(target_engine: Engine | None = None, seed_if_empty: bool = True) -> None:
    """Create database tables if absent and optionally seed sample data."""
    eng = target_engine or default_engine
    Base.metadata.create_all(bind=eng)
    if seed_if_empty:
        db: Session = SessionLocal(bind=eng) if target_engine else SessionLocal()
        try:
            load_sample_dataset(db, reset=False)
        except Exception as exc:
            db.rollback()
            logger.exception("Failed seeding initial sample data: %s", exc)
        finally:
            db.close()
