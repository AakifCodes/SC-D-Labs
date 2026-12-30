"""Unit tests for all six scheduling constraints and partial time-interval overlaps."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.constants import (
    CONFLICT_AVAILABILITY,
    CONFLICT_CAPACITY,
    CONFLICT_CLASSROOM,
    CONFLICT_INSTRUCTOR,
    CONFLICT_LAB,
    CONFLICT_SECTION,
    ROOM_TYPE_LAB,
    ROOM_TYPE_LECTURE,
)
from app.domain.entities import (
    ClassroomDomain,
    CourseDomain,
    InstructorDomain,
    SchedulingContext,
    StudentSectionDomain,
    TimeSlotDomain,
    TimetableEntryDomain,
    intervals_overlap,
    parse_time_to_minutes,
)
from app.validators import build_default_validator


def _make_context() -> SchedulingContext:
    slots = [
        TimeSlotDomain(id=1, day="Monday", start_time="09:00", end_time="10:00", label="S1"),
        TimeSlotDomain(id=2, day="Monday", start_time="10:00", end_time="11:00", label="S2"),
        TimeSlotDomain(id=3, day="Monday", start_time="11:00", end_time="12:00", label="S3"),
        TimeSlotDomain(id=4, day="Monday", start_time="12:00", end_time="13:00", label="Break", is_break=True),
    ]
    return SchedulingContext(
        courses={
            1: CourseDomain(1, "CS101", "Intro CS", 3, 2, 60, False, ROOM_TYPE_LECTURE, 1, 1),
            2: CourseDomain(2, "CS102", "Databases", 3, 2, 60, False, ROOM_TYPE_LECTURE, 1, 1),
            3: CourseDomain(3, "CS101L", "Intro CS Lab", 1, 1, 120, True, ROOM_TYPE_LAB, 2, 2),
        },
        instructors={
            1: InstructorDomain(1, "I1", "Dr. One", unavailable_slot_ids={3}),
            2: InstructorDomain(2, "I2", "Dr. Two"),
        },
        classrooms={
            1: ClassroomDomain(1, "R-101", capacity=50, room_type=ROOM_TYPE_LECTURE),
            2: ClassroomDomain(2, "R-SMALL", capacity=20, room_type=ROOM_TYPE_LECTURE),
            3: ClassroomDomain(3, "LAB-1", capacity=45, room_type=ROOM_TYPE_LAB),
        },
        sections={
            1: StudentSectionDomain(1, "SE-1A", "SE 1A", student_count=40),
            2: StudentSectionDomain(2, "SE-1B", "SE 1B", student_count=35),
        },
        time_slots=slots,
    )


class TestConstraintValidators(unittest.TestCase):
    def setUp(self) -> None:
        self.ctx = _make_context()
        self.validator = build_default_validator()

    def test_partial_time_interval_overlap_helper(self) -> None:
        # 09:00-11:00 vs 10:00-11:00 MUST overlap
        self.assertTrue(
            intervals_overlap(
                parse_time_to_minutes("09:00"),
                parse_time_to_minutes("11:00"),
                parse_time_to_minutes("10:00"),
                parse_time_to_minutes("11:00"),
            )
        )
        # Back-to-back 09:00-10:00 and 10:00-11:00 must NOT overlap
        self.assertFalse(
            intervals_overlap(
                parse_time_to_minutes("09:00"),
                parse_time_to_minutes("10:00"),
                parse_time_to_minutes("10:00"),
                parse_time_to_minutes("11:00"),
            )
        )

    def test_valid_schedule_passes_all_rules(self) -> None:
        entries = [
            TimetableEntryDomain(1, 1, 1, 1, "Monday", "09:00", "10:00", id=1),
            TimetableEntryDomain(2, 1, 1, 1, "Monday", "10:00", "11:00", id=2),
            TimetableEntryDomain(3, 2, 3, 2, "Monday", "09:00", "11:00", id=3),
        ]
        report = self.validator.validate(entries, self.ctx)
        self.assertTrue(report.is_valid)
        self.assertEqual(report.conflict_count, 0)
        self.assertEqual(len(report.checked_rules), 6)

    def test_instructor_partial_overlap_detected(self) -> None:
        entries = [
            TimetableEntryDomain(1, 1, 1, 1, "Monday", "09:00", "11:00", id=1),
            TimetableEntryDomain(2, 1, 3, 2, "Monday", "10:00", "11:00", id=2),
        ]
        report = self.validator.validate(entries, self.ctx)
        self.assertFalse(report.is_valid)
        types = {c.conflict_type for c in report.conflicts}
        self.assertIn(CONFLICT_INSTRUCTOR, types)

    def test_classroom_overlap_detected(self) -> None:
        entries = [
            TimetableEntryDomain(1, 1, 1, 1, "Monday", "09:00", "11:00", id=1),
            TimetableEntryDomain(2, 2, 1, 2, "Monday", "10:00", "11:00", id=2),
        ]
        report = self.validator.validate(entries, self.ctx)
        self.assertFalse(report.is_valid)
        types = {c.conflict_type for c in report.conflicts}
        self.assertIn(CONFLICT_CLASSROOM, types)

    def test_student_section_overlap_detected(self) -> None:
        entries = [
            TimetableEntryDomain(1, 1, 1, 1, "Monday", "09:00", "11:00", id=1),
            TimetableEntryDomain(2, 2, 3, 1, "Monday", "10:00", "11:00", id=2),
        ]
        report = self.validator.validate(entries, self.ctx)
        self.assertFalse(report.is_valid)
        types = {c.conflict_type for c in report.conflicts}
        self.assertIn(CONFLICT_SECTION, types)

    def test_instructor_availability_violation_detected(self) -> None:
        # Dr. One is unavailable during slot 3 (11:00-12:00)
        entries = [
            TimetableEntryDomain(1, 1, 1, 1, "Monday", "11:00", "12:00", id=1),
        ]
        report = self.validator.validate(entries, self.ctx)
        self.assertFalse(report.is_valid)
        types = {c.conflict_type for c in report.conflicts}
        self.assertIn(CONFLICT_AVAILABILITY, types)

    def test_break_period_overlap_detected(self) -> None:
        entries = [
            TimetableEntryDomain(3, 2, 3, 2, "Monday", "11:00", "13:00", id=1),
        ]
        report = self.validator.validate(entries, self.ctx)
        self.assertFalse(report.is_valid)
        types = {c.conflict_type for c in report.conflicts}
        self.assertIn(CONFLICT_AVAILABILITY, types)

    def test_insufficient_classroom_capacity_detected(self) -> None:
        # Section 1 has 40 students, Room 2 has capacity 20
        entries = [
            TimetableEntryDomain(1, 1, 2, 1, "Monday", "09:00", "10:00", id=1),
        ]
        report = self.validator.validate(entries, self.ctx)
        self.assertFalse(report.is_valid)
        types = {c.conflict_type for c in report.conflicts}
        self.assertIn(CONFLICT_CAPACITY, types)

    def test_lab_requirement_violation_detected(self) -> None:
        # Course 3 is a lab, Room 1 is a Lecture Room
        entries = [
            TimetableEntryDomain(3, 2, 1, 2, "Monday", "09:00", "11:00", id=1),
        ]
        report = self.validator.validate(entries, self.ctx)
        self.assertFalse(report.is_valid)
        types = {c.conflict_type for c in report.conflicts}
        self.assertIn(CONFLICT_LAB, types)


if __name__ == "__main__":
    unittest.main()
