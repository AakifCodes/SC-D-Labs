"""Concrete implementations of all six mandatory scheduling constraints."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable

from app.core.constants import (
    CONFLICT_AVAILABILITY,
    CONFLICT_CAPACITY,
    CONFLICT_CLASSROOM,
    CONFLICT_INSTRUCTOR,
    CONFLICT_LAB,
    CONFLICT_SECTION,
    ROOM_TYPE_LAB,
    SEVERITY_ERROR,
)
from app.domain.entities import Conflict, SchedulingContext, TimetableEntryDomain
from app.validators.base import ValidationRule


def _format_range(entry: TimetableEntryDomain) -> str:
    return f"{entry.start_time}–{entry.end_time}"


def _entry_ids(*entries: TimetableEntryDomain) -> list[int]:
    return [e.id for e in entries if e.id is not None]


def _check_pairwise_overlap(
    entries: list[TimetableEntryDomain],
    context: SchedulingContext,
    key_fn: Callable[[TimetableEntryDomain], int],
    conflict_type: str,
    message_builder: Callable[[TimetableEntryDomain, TimetableEntryDomain, SchedulingContext], tuple[str, str]],
    entity_kwargs_builder: Callable[[TimetableEntryDomain, SchedulingContext], dict[str, str | None]],
) -> list[Conflict]:
    """Shared pairwise interval overlap detector grouped by day and resource ID.

    Grouping by `(day, resource_id)` and sorting by start time reduces unnecessary
    O(N^2) comparisons to near-linear scanning while still catching every partial
    overlap (e.g., 09:00-11:00 vs 10:00-11:00).
    """
    grouped: dict[tuple[str, int], list[TimetableEntryDomain]] = defaultdict(list)
    for entry in entries:
        grouped[(entry.day, key_fn(entry))].append(entry)

    conflicts: list[Conflict] = []
    for (_day, _rid), bucket in grouped.items():
        if len(bucket) < 2:
            continue
        sorted_bucket = sorted(bucket, key=lambda e: (e.start_minutes, e.end_minutes))
        for i in range(len(sorted_bucket)):
            e1 = sorted_bucket[i]
            for j in range(i + 1, len(sorted_bucket)):
                e2 = sorted_bucket[j]
                if e2.start_minutes >= e1.end_minutes:
                    break  # Remaining entries start even later; no overlap possible
                if e1.overlaps(e2):
                    c1 = context.courses.get(e1.course_id)
                    c2 = context.courses.get(e2.course_id)
                    msg, suggestion = message_builder(e1, e2, context)
                    extra = entity_kwargs_builder(e1, context)
                    conflicts.append(
                        Conflict(
                            conflict_type=conflict_type,
                            severity=SEVERITY_ERROR,
                            message=msg,
                            entry_ids=_entry_ids(e1, e2),
                            day=e1.day,
                            time_range=f"{_format_range(e1)} overlaps {_format_range(e2)}",
                            course_codes=[
                                c1.course_code if c1 else f"Course#{e1.course_id}",
                                c2.course_code if c2 else f"Course#{e2.course_id}",
                            ],
                            suggestion=suggestion,
                            **extra,
                        )
                    )
    return conflicts


class InstructorConflictRule(ValidationRule):
    """Constraint 1: An instructor cannot teach two overlapping classes."""

    rule_name = "C1: Instructor Conflict"

    def validate(
        self,
        entries: list[TimetableEntryDomain],
        context: SchedulingContext,
    ) -> list[Conflict]:
        def build_msg(e1: TimetableEntryDomain, e2: TimetableEntryDomain, ctx: SchedulingContext) -> tuple[str, str]:
            ins = ctx.instructors.get(e1.instructor_id)
            c1 = ctx.courses.get(e1.course_id)
            c2 = ctx.courses.get(e2.course_id)
            name = ins.name if ins else f"Instructor#{e1.instructor_id}"
            code1 = c1.course_code if c1 else f"#{e1.course_id}"
            code2 = c2.course_code if c2 else f"#{e2.course_id}"
            return (
                f"Instructor {name} is double-booked on {e1.day}: {code1} ({_format_range(e1)}) overlaps {code2} ({_format_range(e2)}).",
                f"Move {code1} or {code2} to a non-overlapping slot or assign another available instructor.",
            )

        return _check_pairwise_overlap(
            entries,
            context,
            key_fn=lambda e: e.instructor_id,
            conflict_type=CONFLICT_INSTRUCTOR,
            message_builder=build_msg,
            entity_kwargs_builder=lambda e, ctx: {
                "instructor_name": ctx.instructors[e.instructor_id].name if e.instructor_id in ctx.instructors else None
            },
        )


class ClassroomConflictRule(ValidationRule):
    """Constraint 2: A classroom cannot host two overlapping classes."""

    rule_name = "C2: Classroom Conflict"

    def validate(
        self,
        entries: list[TimetableEntryDomain],
        context: SchedulingContext,
    ) -> list[Conflict]:
        def build_msg(e1: TimetableEntryDomain, e2: TimetableEntryDomain, ctx: SchedulingContext) -> tuple[str, str]:
            room = ctx.classrooms.get(e1.classroom_id)
            c1 = ctx.courses.get(e1.course_id)
            c2 = ctx.courses.get(e2.course_id)
            rname = room.room_number if room else f"Room#{e1.classroom_id}"
            code1 = c1.course_code if c1 else f"#{e1.course_id}"
            code2 = c2.course_code if c2 else f"#{e2.course_id}"
            return (
                f"Classroom {rname} is double-booked on {e1.day}: {code1} ({_format_range(e1)}) overlaps {code2} ({_format_range(e2)}).",
                f"Reassign {code1} or {code2} to another suitable classroom or time slot.",
            )

        return _check_pairwise_overlap(
            entries,
            context,
            key_fn=lambda e: e.classroom_id,
            conflict_type=CONFLICT_CLASSROOM,
            message_builder=build_msg,
            entity_kwargs_builder=lambda e, ctx: {
                "room_number": ctx.classrooms[e.classroom_id].room_number if e.classroom_id in ctx.classrooms else None
            },
        )


class SectionConflictRule(ValidationRule):
    """Constraint 3: A student section cannot attend two overlapping classes."""

    rule_name = "C3: Student Section Conflict"

    def validate(
        self,
        entries: list[TimetableEntryDomain],
        context: SchedulingContext,
    ) -> list[Conflict]:
        def build_msg(e1: TimetableEntryDomain, e2: TimetableEntryDomain, ctx: SchedulingContext) -> tuple[str, str]:
            sec = ctx.sections.get(e1.section_id)
            c1 = ctx.courses.get(e1.course_id)
            c2 = ctx.courses.get(e2.course_id)
            scode = sec.code if sec else f"Section#{e1.section_id}"
            code1 = c1.course_code if c1 else f"#{e1.course_id}"
            code2 = c2.course_code if c2 else f"#{e2.course_id}"
            return (
                f"Student section {scode} has overlapping classes on {e1.day}: {code1} ({_format_range(e1)}) overlaps {code2} ({_format_range(e2)}).",
                f"Reschedule {code1} or {code2} to a free time slot for section {scode}.",
            )

        return _check_pairwise_overlap(
            entries,
            context,
            key_fn=lambda e: e.section_id,
            conflict_type=CONFLICT_SECTION,
            message_builder=build_msg,
            entity_kwargs_builder=lambda e, ctx: {
                "section_code": ctx.sections[e.section_id].code if e.section_id in ctx.sections else None
            },
        )


class InstructorAvailabilityRule(ValidationRule):
    """Constraint 4: Instructors may only be scheduled during available slots."""

    rule_name = "C4: Instructor Availability"

    def validate(
        self,
        entries: list[TimetableEntryDomain],
        context: SchedulingContext,
    ) -> list[Conflict]:
        conflicts: list[Conflict] = []
        active_by_day: dict[str, list] = defaultdict(list)
        breaks_by_day: dict[str, list] = defaultdict(list)
        for slot in context.time_slots:
            if slot.is_break:
                breaks_by_day[slot.day].append(slot)
            else:
                active_by_day[slot.day].append(slot)

        for entry in entries:
            instructor = context.instructors.get(entry.instructor_id)
            course = context.courses.get(entry.course_id)
            if not instructor:
                continue
            code = course.course_code if course else f"Course#{entry.course_id}"

            # Check overlap with configured break periods
            for brk in breaks_by_day.get(entry.day, []):
                if brk.overlaps_range(entry.day, entry.start_time, entry.end_time):
                    conflicts.append(
                        Conflict(
                            conflict_type=CONFLICT_AVAILABILITY,
                            severity=SEVERITY_ERROR,
                            message=(
                                f"{code} ({entry.day} {_format_range(entry)}) overlaps configured break "
                                f"'{brk.label}' ({brk.start_time}–{brk.end_time})."
                            ),
                            entry_ids=_entry_ids(entry),
                            day=entry.day,
                            time_range=_format_range(entry),
                            course_codes=[code],
                            instructor_name=instructor.name,
                            suggestion="Move this session outside break periods.",
                        )
                    )
                    break

            # Check unavailable slots overlapped by this entry
            for slot in active_by_day.get(entry.day, []):
                if slot.overlaps_range(entry.day, entry.start_time, entry.end_time):
                    if not instructor.is_available_for_slot(slot.id):
                        conflicts.append(
                            Conflict(
                                conflict_type=CONFLICT_AVAILABILITY,
                                severity=SEVERITY_ERROR,
                                message=(
                                    f"Instructor {instructor.name} is unavailable on {entry.day} "
                                    f"{slot.start_time}–{slot.end_time} (scheduled for {code} at {_format_range(entry)})."
                                ),
                                entry_ids=_entry_ids(entry),
                                day=entry.day,
                                time_range=_format_range(entry),
                                course_codes=[code],
                                instructor_name=instructor.name,
                                suggestion=f"Move {code} to an available slot for {instructor.name} or update availability.",
                            )
                        )
                        break
        return conflicts


class ClassroomCapacityRule(ValidationRule):
    """Constraint 5: Classroom capacity must meet or exceed section student count."""

    rule_name = "C5: Classroom Capacity"

    def validate(
        self,
        entries: list[TimetableEntryDomain],
        context: SchedulingContext,
    ) -> list[Conflict]:
        conflicts: list[Conflict] = []
        for entry in entries:
            room = context.classrooms.get(entry.classroom_id)
            section = context.sections.get(entry.section_id)
            course = context.courses.get(entry.course_id)
            if not room or not section:
                continue
            if room.capacity < section.student_count:
                code = course.course_code if course else f"Course#{entry.course_id}"
                conflicts.append(
                    Conflict(
                        conflict_type=CONFLICT_CAPACITY,
                        severity=SEVERITY_ERROR,
                        message=(
                            f"Classroom {room.room_number} (capacity {room.capacity}) is too small for "
                            f"section {section.code} ({section.student_count} students) in {code}."
                        ),
                        entry_ids=_entry_ids(entry),
                        day=entry.day,
                        time_range=_format_range(entry),
                        course_codes=[code],
                        room_number=room.room_number,
                        section_code=section.code,
                        suggestion=f"Assign a classroom with capacity ≥ {section.student_count}.",
                    )
                )
        return conflicts


class LabRequirementRule(ValidationRule):
    """Constraint 6: Laboratory courses must be assigned to an available Laboratory room."""

    rule_name = "C6: Laboratory Requirement"

    def validate(
        self,
        entries: list[TimetableEntryDomain],
        context: SchedulingContext,
    ) -> list[Conflict]:
        conflicts: list[Conflict] = []
        for entry in entries:
            room = context.classrooms.get(entry.classroom_id)
            course = context.courses.get(entry.course_id)
            if not room or not course:
                continue

            if not room.is_available:
                conflicts.append(
                    Conflict(
                        conflict_type=CONFLICT_LAB,
                        severity=SEVERITY_ERROR,
                        message=f"Classroom {room.room_number} is marked unavailable and cannot host {course.course_code}.",
                        entry_ids=_entry_ids(entry),
                        day=entry.day,
                        time_range=_format_range(entry),
                        course_codes=[course.course_code],
                        room_number=room.room_number,
                        suggestion="Select an available classroom.",
                    )
                )
                continue

            if course.is_lab and not room.supports_lab():
                conflicts.append(
                    Conflict(
                        conflict_type=CONFLICT_LAB,
                        severity=SEVERITY_ERROR,
                        message=(
                            f"Laboratory course {course.course_code} is assigned to non-laboratory room "
                            f"{room.room_number} ({room.room_type})."
                        ),
                        entry_ids=_entry_ids(entry),
                        day=entry.day,
                        time_range=_format_range(entry),
                        course_codes=[course.course_code],
                        room_number=room.room_number,
                        suggestion=f"Reassign {course.course_code} to a '{ROOM_TYPE_LAB}' classroom.",
                    )
                )
            elif course.required_room_type and room.room_type != course.required_room_type:
                conflicts.append(
                    Conflict(
                        conflict_type=CONFLICT_LAB,
                        severity=SEVERITY_ERROR,
                        message=(
                            f"Course {course.course_code} requires '{course.required_room_type}', "
                            f"but is assigned to {room.room_number} ('{room.room_type}')."
                        ),
                        entry_ids=_entry_ids(entry),
                        day=entry.day,
                        time_range=_format_range(entry),
                        course_codes=[course.course_code],
                        room_number=room.room_number,
                        suggestion=f"Assign a '{course.required_room_type}' classroom.",
                    )
                )
        return conflicts
