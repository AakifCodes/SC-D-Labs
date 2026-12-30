"""Pure OOP domain entities independent of SQLAlchemy and FastAPI.

This separation enforces LO2 (modular OOP design) and DIP (high-level
scheduling and validation logic depend on pure domain types, not ORM models).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.core.constants import MINUTES_PER_HOUR, ROOM_TYPE_LAB, SEVERITY_ERROR


def parse_time_to_minutes(time_str: str) -> int:
    """Convert HH:MM string to integer minutes since midnight."""
    parts = time_str.strip().split(":")
    if len(parts) != 2:
        raise ValueError(f"Invalid time format '{time_str}'. Expected HH:MM.")
    hour, minute = int(parts[0]), int(parts[1])
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"Time out of range: '{time_str}'.")
    return hour * MINUTES_PER_HOUR + minute


def minutes_to_time_str(total_minutes: int) -> str:
    """Convert integer minutes since midnight to HH:MM."""
    hour = total_minutes // MINUTES_PER_HOUR
    minute = total_minutes % MINUTES_PER_HOUR
    return f"{hour:02d}:{minute:02d}"


def intervals_overlap(start1: int, end1: int, start2: int, end2: int) -> bool:
    """Return True if half-open intervals [start1, end1) and [start2, end2) overlap.

    Handles identical slots, containment, and partial overlaps (e.g., 09:00-11:00 vs 10:00-11:00).
    Back-to-back intervals (09:00-10:00 and 10:00-11:00) do NOT overlap.
    """
    return start1 < end2 and start2 < end1


@dataclass(frozen=True)
class StudentSectionDomain:
    id: int
    code: str
    name: str
    student_count: int


@dataclass(frozen=True)
class ClassroomDomain:
    id: int
    room_number: str
    capacity: int
    room_type: str
    is_available: bool = True

    def supports_lab(self) -> bool:
        return self.room_type == ROOM_TYPE_LAB

    def can_host(self, section: StudentSectionDomain, required_room_type: str, is_lab: bool) -> bool:
        if not self.is_available:
            return False
        if self.capacity < section.student_count:
            return False
        if is_lab and not self.supports_lab():
            return False
        if required_room_type and self.room_type != required_room_type:
            return False
        return True


@dataclass(frozen=True)
class TimeSlotDomain:
    id: int
    day: str
    start_time: str
    end_time: str
    label: str = ""
    is_break: bool = False
    slot_order: int = 1

    @property
    def start_minutes(self) -> int:
        return parse_time_to_minutes(self.start_time)

    @property
    def end_minutes(self) -> int:
        return parse_time_to_minutes(self.end_time)

    @property
    def duration_minutes(self) -> int:
        return self.end_minutes - self.start_minutes

    def overlaps(self, other: TimeSlotDomain) -> bool:
        if self.day != other.day:
            return False
        return intervals_overlap(self.start_minutes, self.end_minutes, other.start_minutes, other.end_minutes)

    def overlaps_range(self, day: str, start_time: str, end_time: str) -> bool:
        if self.day != day:
            return False
        return intervals_overlap(
            self.start_minutes,
            self.end_minutes,
            parse_time_to_minutes(start_time),
            parse_time_to_minutes(end_time),
        )


@dataclass
class InstructorDomain:
    id: int
    employee_code: str
    name: str
    unavailable_slot_ids: set[int] = field(default_factory=set)
    preferred_slot_ids: set[int] = field(default_factory=set)
    max_daily_hours: int = 6

    def is_available_for_slot(self, slot_id: int) -> bool:
        return slot_id not in self.unavailable_slot_ids

    def is_preferred_slot(self, slot_id: int) -> bool:
        return slot_id in self.preferred_slot_ids


@dataclass(frozen=True)
class CourseDomain:
    id: int
    course_code: str
    title: str
    credit_hours: int
    weekly_sessions: int
    session_duration_minutes: int
    is_lab: bool
    required_room_type: str
    instructor_id: int
    section_id: int


@dataclass
class TimetableEntryDomain:
    course_id: int
    instructor_id: int
    classroom_id: int
    section_id: int
    day: str
    start_time: str
    end_time: str
    session_number: int = 1
    id: int | None = None
    is_manual_override: bool = False
    notes: str | None = None

    @property
    def start_minutes(self) -> int:
        return parse_time_to_minutes(self.start_time)

    @property
    def end_minutes(self) -> int:
        return parse_time_to_minutes(self.end_time)

    def covers_minutes(self) -> tuple[int, int]:
        return (self.start_minutes, self.end_minutes)

    def overlaps(self, other: TimetableEntryDomain) -> bool:
        if self.day != other.day:
            return False
        return intervals_overlap(self.start_minutes, self.end_minutes, other.start_minutes, other.end_minutes)


@dataclass
class Conflict:
    conflict_type: str
    message: str
    severity: str = SEVERITY_ERROR
    entry_ids: list[int] = field(default_factory=list)
    day: str | None = None
    time_range: str | None = None
    course_codes: list[str] = field(default_factory=list)
    instructor_name: str | None = None
    room_number: str | None = None
    section_code: str | None = None
    suggestion: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "conflict_type": self.conflict_type,
            "severity": self.severity,
            "message": self.message,
            "entry_ids": self.entry_ids,
            "day": self.day,
            "time_range": self.time_range,
            "course_codes": self.course_codes,
            "instructor_name": self.instructor_name,
            "room_number": self.room_number,
            "section_code": self.section_code,
            "suggestion": self.suggestion,
        }


@dataclass
class ValidationReport:
    is_valid: bool
    conflicts: list[Conflict] = field(default_factory=list)
    checked_rules: list[str] = field(default_factory=list)

    @property
    def conflict_count(self) -> int:
        return sum(1 for c in self.conflicts if c.severity == SEVERITY_ERROR)

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "conflict_count": self.conflict_count,
            "conflicts": [c.to_dict() for c in self.conflicts],
            "checked_rules": self.checked_rules,
        }


@dataclass
class SchedulingContext:
    """Lookup bundle passed to validators, scheduler, and quality scorer."""

    courses: dict[int, CourseDomain]
    instructors: dict[int, InstructorDomain]
    classrooms: dict[int, ClassroomDomain]
    sections: dict[int, StudentSectionDomain]
    time_slots: list[TimeSlotDomain]

    @property
    def active_slots(self) -> list[TimeSlotDomain]:
        return [s for s in self.time_slots if not s.is_break]


@dataclass
class TimetableDomain:
    name: str
    entries: list[TimetableEntryDomain] = field(default_factory=list)
    version_id: int | None = None
