"""InstructorAvailability ORM model."""
from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class InstructorAvailability(Base):
    __tablename__ = "instructor_availability"
    __table_args__ = (
        UniqueConstraint("instructor_id", "time_slot_id", name="uq_instructor_slot_availability"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    instructor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("instructors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    time_slot_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("time_slots.id", ondelete="CASCADE"), nullable=False, index=True
    )
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_preferred: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    instructor = relationship("Instructor", back_populates="availability_rules")
    time_slot = relationship("TimeSlot", back_populates="availability_rules")
