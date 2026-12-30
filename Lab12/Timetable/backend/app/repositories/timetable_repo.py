"""Repository for TimetableVersion and TimetableEntry entities."""
from __future__ import annotations

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.timetable_entry import TimetableEntry
from app.models.timetable_version import TimetableVersion
from app.repositories.base import BaseRepository


class TimetableRepository(BaseRepository[TimetableVersion]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, TimetableVersion)

    def list_versions(self) -> list[TimetableVersion]:
        stmt = select(TimetableVersion).order_by(TimetableVersion.id.desc())
        return list(self.db.scalars(stmt).all())

    def get_active_version(self) -> TimetableVersion | None:
        stmt = select(TimetableVersion).where(TimetableVersion.is_active.is_(True)).order_by(TimetableVersion.id.desc())
        return self.db.scalar(stmt)

    def get_version_with_entries(self, version_id: int) -> TimetableVersion | None:
        stmt = (
            select(TimetableVersion)
            .where(TimetableVersion.id == version_id)
            .options(
                selectinload(TimetableVersion.entries).joinedload(TimetableEntry.course),
                selectinload(TimetableVersion.entries).joinedload(TimetableEntry.instructor),
                selectinload(TimetableVersion.entries).joinedload(TimetableEntry.classroom),
                selectinload(TimetableVersion.entries).joinedload(TimetableEntry.section),
            )
        )
        return self.db.scalar(stmt)

    def get_entry(self, entry_id: int) -> TimetableEntry | None:
        stmt = (
            select(TimetableEntry)
            .where(TimetableEntry.id == entry_id)
            .options(
                joinedload(TimetableEntry.course),
                joinedload(TimetableEntry.instructor),
                joinedload(TimetableEntry.classroom),
                joinedload(TimetableEntry.section),
            )
        )
        return self.db.scalar(stmt)

    def set_active_version(self, version_id: int) -> None:
        self.db.execute(update(TimetableVersion).values(is_active=False))
        self.db.execute(
            update(TimetableVersion).where(TimetableVersion.id == version_id).values(is_active=True)
        )
        self.db.flush()

    def create_entry(self, entry: TimetableEntry) -> TimetableEntry:
        self.db.add(entry)
        self.db.flush()
        self.db.refresh(entry)
        return entry
