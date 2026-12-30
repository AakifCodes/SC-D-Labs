"""TimeSlot ORM model."""
from __future__ import annotations

from sqlalchemy import Boolean, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class TimeSlot(Base):
    __tablename__ = "time_slots"
    __table_args__ = (
        UniqueConstraint("day", "start_time", "end_time", name="uq_time_slot_interval"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    day: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    start_time: Mapped[str] = mapped_column(String(5), nullable=False)
    end_time: Mapped[str] = mapped_column(String(5), nullable=False)
    label: Mapped[str] = mapped_column(String(60), nullable=False, default="Slot")
    is_break: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    slot_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    availability_rules = relationship(
        "InstructorAvailability",
        back_populates="time_slot",
        cascade="all, delete-orphan",
    )
