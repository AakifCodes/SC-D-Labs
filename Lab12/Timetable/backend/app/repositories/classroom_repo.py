"""Repository for Classroom entities."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.classroom import Classroom
from app.models.timetable_entry import TimetableEntry
from app.repositories.base import BaseRepository


class ClassroomRepository(BaseRepository[Classroom]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, Classroom)

    def get_by_room_number(self, room_number: str) -> Classroom | None:
        stmt = select(Classroom).where(func.lower(Classroom.room_number) == room_number.strip().lower())
        return self.db.scalar(stmt)

    def list_ordered(self) -> list[Classroom]:
        return list(self.db.scalars(select(Classroom).order_by(Classroom.room_number)).all())

    def count_references(self, classroom_id: int) -> int:
        return self.db.scalar(
            select(func.count(TimetableEntry.id)).where(TimetableEntry.classroom_id == classroom_id)
        ) or 0
