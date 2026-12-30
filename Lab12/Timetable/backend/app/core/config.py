"""Application configuration loaded from environment variables."""
from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.constants import (
    DEFAULT_SOLVER_TIME_LIMIT_SECONDS,
    DEFAULT_STRATEGY,
)


def is_frozen() -> bool:
    """Return True when running inside a PyInstaller executable."""
    return bool(getattr(sys, "frozen", False))


def get_base_dir() -> Path:
    """Return project root directory (or PyInstaller _MEIPASS bundle directory)."""
    if is_frozen():
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[3]


def get_user_data_dir() -> Path:
    """Return a writable persistent directory for SQLite storage.

    When packaged with PyInstaller, never write the database inside `_MEIPASS`
    because it is temporary and deleted on exit.
    """
    if is_frozen():
        if sys.platform == "win32":
            local_app_data = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
            base = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
        else:
            base = Path.home() / ".local" / "share"
        target = base / "SmartTimetable"
        target.mkdir(parents=True, exist_ok=True)
        return target
    return get_base_dir()


def get_default_database_url() -> str:
    """Compute default SQLite database URL."""
    db_path = get_user_data_dir() / "smart_timetable.db"
    return f"sqlite:///{db_path.as_posix()}"


def get_sample_data_path() -> Path:
    """Return path to sample_data.json in dev or packaged mode."""
    candidates = [
        get_base_dir() / "data" / "sample_data.json",
        Path(__file__).resolve().parents[2] / "data" / "sample_data.json",
    ]
    for path in candidates:
        if path.exists():
            return path
    return candidates[0]


def get_frontend_dist_dir() -> Path | None:
    """Locate the built React production directory when available."""
    candidates = [
        get_base_dir() / "frontend_dist",
        get_base_dir() / "frontend" / "dist",
        Path(__file__).resolve().parents[2] / "static",
    ]
    for path in candidates:
        if (path / "index.html").exists():
            return path
    return None


class Settings(BaseSettings):
    """Typed application settings loaded from `.env` and environment."""

    app_name: str = "Smart University Timetable Generator"
    app_version: str = "1.0.0"
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    debug: bool = False
    open_browser: bool = True

    database_url: str = ""
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://127.0.0.1:8000"
    initial_admin_email: str = "admin@smarttimetable.local"
    initial_admin_password: str = "AdminDemo2026!"
    initial_viewer_email: str = "viewer@smarttimetable.local"
    initial_viewer_password: str = "StudentViewer2026!"

    solver_time_limit_seconds: float = DEFAULT_SOLVER_TIME_LIMIT_SECONDS
    default_optimization_strategy: str = DEFAULT_STRATEGY

    # AI Provider configuration
    ai_provider: str = "fallback"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    ai_timeout_seconds: float = 20.0

    model_config = SettingsConfigDict(
        env_file=str(get_base_dir() / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("initial_admin_password", "initial_viewer_password")
    @classmethod
    def validate_initial_password(cls, value: str) -> str:
        if not 12 <= len(value) <= 128:
            raise ValueError("Initial administrator and viewer passwords must be 12–128 characters.")
        return value

    @property
    def resolved_database_url(self) -> str:
        if self.database_url and self.database_url.strip():
            raw = self.database_url.strip()
            # Keep relative sqlite paths anchored to user_data_dir when frozen
            if is_frozen() and raw.startswith("sqlite:///./"):
                return get_default_database_url()
            return raw
        return get_default_database_url()

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
