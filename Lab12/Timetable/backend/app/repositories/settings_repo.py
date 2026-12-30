"""Repository for ApplicationSetting entities."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.application_setting import ApplicationSetting
from app.repositories.base import BaseRepository


class SettingsRepository(BaseRepository[ApplicationSetting]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ApplicationSetting)

    def get_by_key(self, key: str) -> ApplicationSetting | None:
        return self.db.scalar(select(ApplicationSetting).where(ApplicationSetting.key == key))

    def upsert(self, key: str, value: str, description: str | None = None) -> ApplicationSetting:
        existing = self.get_by_key(key)
        if existing:
            existing.value = value
            if description is not None:
                existing.description = description
            self.db.flush()
            self.db.refresh(existing)
            return existing
        rec = ApplicationSetting(key=key, value=value, description=description)
        return self.add(rec)
