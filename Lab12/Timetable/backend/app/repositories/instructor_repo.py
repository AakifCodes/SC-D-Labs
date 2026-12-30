"""Repository for Instructor and InstructorAvailability entities."""
from __future__ import annotations

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from app.models.course import Course
from app.models.instructor import Instructor
from app.models.instructor_availability import InstructorAvailability
from app.models.timetable_entry import TimetableEntry
from app.repositories.base import BaseRepository


class InstructorRepository(BaseRepository[Instructor]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, Instructor)

    def get_with_details(self, instructor_id: int) -> Instructor | None:
        stmt = (
            select(Instructor)
            .where(Instructor.id == instructor_id)
            .options(
                selectinload(Instructor.courses),
                selectinload(Instructor.availability_rules).selectinload(InstructorAvailability.time_slot),
            )
        )
        return self.db.scalar(stmt)

    def get_by_code(self, employee_code: str) -> Instructor | None:
        stmt = select(Instructor).where(func.lower(Instructor.employee_code) == employee_code.strip().lower())
        return self.db.scalar(stmt)

    def get_by_email(self, email: str) -> Instructor | None:
        stmt = select(Instructor).where(func.lower(Instructor.email) == email.strip().lower())
        return self.db.scalar(stmt)

    def list_with_details(self) -> list[Instructor]:
        stmt = (
            select(Instructor)
            .options(
                selectinload(Instructor.courses),
                selectinload(Instructor.availability_rules).selectinload(InstructorAvailability.time_slot),
            )
            .order_by(Instructor.name)
        )
        return list(self.db.scalars(stmt).all())

    def replace_availability(
        self,
        instructor_id: int,
        rules: list[tuple[int, bool, bool]],
    ) -> list[InstructorAvailability]:
        self.db.execute(
            delete(InstructorAvailability).where(InstructorAvailability.instructor_id == instructor_id)
        )
        created: list[InstructorAvailability] = []
        for slot_id, is_available, is_preferred in rules:
            rec = InstructorAvailability(
                instructor_id=instructor_id,
                time_slot_id=slot_id,
                is_available=is_available,
                is_preferred=is_preferred if is_available else False,
            )
            self.db.add(rec)
            created.append(rec)
        self.db.flush()
        return created

    def count_references(self, instructor_id: int) -> int:
        c_cnt = self.db.scalar(select(func.count(Course.id)).where(Course.instructor_id == instructor_id)) or 0
        e_cnt = self.db.scalar(
            select(func.count(TimetableEntry.id)).where(TimetableEntry.instructor_id == instructor_id)
        ) or 0
        return c_cnt + e_cnt
