"""Repository for TimeSlot entities."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import WEEKDAY_ORDER
from app.models.time_slot import TimeSlot
from app.repositories.base import BaseRepository


class TimeSlotRepository(BaseRepository[TimeSlot]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, TimeSlot)

    def list_ordered(self) -> list[TimeSlot]:
        slots = list(self.db.scalars(select(TimeSlot)).all())
        slots.sort(key=lambda s: (WEEKDAY_ORDER.get(s.day, 99), s.start_time, s.slot_order))
        return slots

    def find_exact(self, day: str, start_time: str, end_time: str) -> TimeSlot | None:
        stmt = select(TimeSlot).where(
            TimeSlot.day == day,
            TimeSlot.start_time == start_time,
            TimeSlot.end_time == end_time,
        )
        return self.db.scalar(stmt)
