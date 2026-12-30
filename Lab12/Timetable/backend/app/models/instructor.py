"""Instructor ORM model."""
from __future__ import annotations

from datetime import UTC, datetime, timezone

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Instructor(Base):
    __tablename__ = "instructors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str | None] = mapped_column(String(150), unique=True, nullable=True)
    department: Mapped[str] = mapped_column(String(100), nullable=False, default="General")
    max_daily_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=6)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    courses = relationship("Course", back_populates="instructor")
    availability_rules = relationship(
        "InstructorAvailability",
        back_populates="instructor",
        cascade="all, delete-orphan",
    )
    timetable_entries = relationship("TimetableEntry", back_populates="instructor")
