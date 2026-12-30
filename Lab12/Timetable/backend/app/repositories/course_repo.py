"""Repository for Course entities."""
from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.course import Course
from app.models.timetable_entry import TimetableEntry
from app.repositories.base import BaseRepository


class CourseRepository(BaseRepository[Course]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, Course)

    def get_by_code(self, course_code: str) -> Course | None:
        stmt = select(Course).where(func.lower(Course.course_code) == course_code.strip().lower())
        return self.db.scalar(stmt)

    def get_with_relations(self, course_id: int) -> Course | None:
        stmt = (
            select(Course)
            .where(Course.id == course_id)
            .options(joinedload(Course.instructor), joinedload(Course.section))
        )
        return self.db.scalar(stmt)

    def list_with_relations(self, search: str | None = None) -> list[Course]:
        stmt = (
            select(Course)
            .options(joinedload(Course.instructor), joinedload(Course.section))
            .order_by(Course.course_code)
        )
        if search and search.strip():
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(or_(Course.course_code.ilike(pattern), Course.title.ilike(pattern)))
        return list(self.db.scalars(stmt).all())

    def count_references(self, course_id: int) -> int:
        return self.db.scalar(
            select(func.count(TimetableEntry.id)).where(TimetableEntry.course_id == course_id)
        ) or 0
