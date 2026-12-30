"""Repository for StudentSection entities."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.course import Course
from app.models.student_section import StudentSection
from app.models.timetable_entry import TimetableEntry
from app.repositories.base import BaseRepository


class SectionRepository(BaseRepository[StudentSection]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, StudentSection)

    def get_by_code(self, code: str) -> StudentSection | None:
        stmt = select(StudentSection).where(func.lower(StudentSection.code) == code.strip().lower())
        return self.db.scalar(stmt)

    def list_ordered(self) -> list[StudentSection]:
        return list(self.db.scalars(select(StudentSection).order_by(StudentSection.code)).all())

    def count_references(self, section_id: int) -> int:
        c_cnt = self.db.scalar(select(func.count(Course.id)).where(Course.section_id == section_id)) or 0
        e_cnt = self.db.scalar(select(func.count(TimetableEntry.id)).where(TimetableEntry.section_id == section_id)) or 0
        return c_cnt + e_cnt
