"""Repository for ActivityLog entities."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.activity_log import ActivityLog
from app.repositories.base import BaseRepository


class ActivityRepository(BaseRepository[ActivityLog]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, ActivityLog)

    def list_recent(self, limit: int = 12) -> list[ActivityLog]:
        stmt = select(ActivityLog).order_by(ActivityLog.id.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())
