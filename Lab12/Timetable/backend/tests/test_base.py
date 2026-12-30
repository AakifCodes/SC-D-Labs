"""Shared fixtures for isolated backend unittest test cases."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import event

import app.models
from app.database.base import Base
from app.database.seed_data import load_sample_dataset
from app.database.session import _configure_sqlite_pragmas


class IsolatedDBTestCase(unittest.TestCase):
    """Base TestCase providing a fresh temporary SQLite database per test."""

    def setUp(self) -> None:
        fd, self._db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.engine = create_engine(
            f"sqlite:///{self._db_path}",
            connect_args={"check_same_thread": False},
            future=True,
        )
        event.listen(self.engine, "connect", _configure_sqlite_pragmas)
        Base.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(
            bind=self.engine, autoflush=False, autocommit=False, expire_on_commit=False
        )
        self.db = self.SessionLocal()
        load_sample_dataset(self.db, reset=True)

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()
        try:
            os.remove(self._db_path)
        except OSError:
            pass
