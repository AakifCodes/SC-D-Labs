"""Student section ORM model."""
from __future__ import annotations

from datetime import UTC, datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class StudentSection(Base):
    __tablename__ = "student_sections"
    __table_args__ = (
        CheckConstraint("student_count > 0", name="ck_section_student_count_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    department: Mapped[str] = mapped_column(String(100), nullable=False, default="General")
    semester: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    student_count: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    courses = relationship("Course", back_populates="section")
    timetable_entries = relationship("TimetableEntry", back_populates="section")
