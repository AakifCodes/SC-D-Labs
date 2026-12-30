"""Course ORM model."""
from __future__ import annotations

from datetime import UTC, datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint("credit_hours >= 1", name="ck_course_credit_hours_positive"),
        CheckConstraint("weekly_sessions >= 1", name="ck_course_weekly_sessions_positive"),
        CheckConstraint("session_duration_minutes >= 15", name="ck_course_duration_min"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    credit_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    weekly_sessions: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    session_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    is_lab: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    required_room_type: Mapped[str] = mapped_column(String(30), nullable=False, default="Lecture Room")
    instructor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    section_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("student_sections.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    instructor = relationship("Instructor", back_populates="courses")
    section = relationship("StudentSection", back_populates="courses")
    timetable_entries = relationship("TimetableEntry", back_populates="course")
