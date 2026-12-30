"""Sample data loader seeding realistic academic data from data/sample_data.json."""
from __future__ import annotations

import json
import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_sample_data_path
from app.models import (
    ActivityLog,
    ApplicationSetting,
    Classroom,
    Course,
    Instructor,
    InstructorAvailability,
    StudentSection,
    TimeSlot,
    TimetableEntry,
    TimetableVersion,
)

logger = logging.getLogger(__name__)


def load_sample_dataset(db: Session, reset: bool = False) -> dict[str, int]:
    """Load data/sample_data.json into SQLite.

    When `reset=True`, clears all scheduling tables first so the demo state
    can be cleanly restored at any time.
    """
    if reset:
        db.query(TimetableEntry).delete()
        db.query(TimetableVersion).delete()
        db.query(Course).delete()
        db.query(InstructorAvailability).delete()
        db.query(Instructor).delete()
        db.query(Classroom).delete()
        db.query(StudentSection).delete()
        db.query(TimeSlot).delete()
        db.flush()
    else:
        existing_courses = db.scalar(select(func.count(Course.id))) or 0
        existing_slots = db.scalar(select(func.count(TimeSlot.id))) or 0
        if existing_courses > 0 or existing_slots > 0:
            return {"skipped": 1}

    sample_path = get_sample_data_path()
    with open(sample_path, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    # 1. Time slots
    slot_lookup: dict[tuple[str, str], TimeSlot] = {}
    slots_by_start: dict[str, list[TimeSlot]] = {}
    for s in data["time_slots"]:
        slot = TimeSlot(
            day=s["day"],
            start_time=s["start_time"],
            end_time=s["end_time"],
            label=s["label"],
            is_break=s.get("is_break", False),
            slot_order=s.get("slot_order", 1),
        )
        db.add(slot)
        db.flush()
        slot_lookup[(slot.day, slot.start_time)] = slot
        if not slot.is_break:
            slots_by_start.setdefault(slot.start_time, []).append(slot)

    # 2. Student sections
    section_map: dict[str, StudentSection] = {}
    for sec in data["student_sections"]:
        rec = StudentSection(
            code=sec["code"],
            name=sec["name"],
            department=sec.get("department", "General"),
            semester=sec.get("semester", 1),
            student_count=sec["student_count"],
        )
        db.add(rec)
        db.flush()
        section_map[rec.code] = rec

    # 3. Classrooms
    for room in data["classrooms"]:
        db.add(
            Classroom(
                room_number=room["room_number"],
                building=room.get("building", "Main Block"),
                capacity=room["capacity"],
                room_type=room["room_type"],
                is_available=room.get("is_available", True),
            )
        )
    db.flush()

    # 4. Instructors & availability rules
    instructor_map: dict[str, Instructor] = {}
    for ins in data["instructors"]:
        rec = Instructor(
            employee_code=ins["employee_code"],
            name=ins["name"],
            email=ins.get("email"),
            department=ins.get("department", "General"),
            max_daily_hours=ins.get("max_daily_hours", 6),
        )
        db.add(rec)
        db.flush()
        instructor_map[rec.employee_code] = rec

        unavailable_ids: set[int] = set()
        for rule in ins.get("unavailable_rules", []):
            day = rule["day"]
            for st in rule["start_times"]:
                target = slot_lookup.get((day, st))
                if target:
                    unavailable_ids.add(target.id)

        preferred_starts = set(ins.get("preferred_slots", []))
        for st_time, slot_list in slots_by_start.items():
            for slot in slot_list:
                is_avail = slot.id not in unavailable_ids
                is_pref = is_avail and (st_time in preferred_starts)
                if not is_avail or is_pref:
                    db.add(
                        InstructorAvailability(
                            instructor_id=rec.id,
                            time_slot_id=slot.id,
                            is_available=is_avail,
                            is_preferred=is_pref,
                        )
                    )
    db.flush()

    # 5. Courses
    for c in data["courses"]:
        db.add(
            Course(
                course_code=c["course_code"],
                title=c["title"],
                credit_hours=c.get("credit_hours", 3),
                weekly_sessions=c.get("weekly_sessions", 2),
                session_duration_minutes=c.get("session_duration_minutes", 60),
                is_lab=c.get("is_lab", False),
                required_room_type=c.get("required_room_type", "Lecture Room"),
                instructor_id=instructor_map[c["instructor_code"]].id,
                section_id=section_map[c["section_code"]].id,
            )
        )

    # 6. Default application settings
    defaults = [
        ("institution_name", "Smart University — Department of Computing", "Displayed in PDF exports & dashboard"),
        ("academic_term", "Fall 2026", "Current academic semester"),
        ("default_strategy", "balanced", "Default CP-SAT optimization strategy"),
        ("solver_time_limit_seconds", "15", "Max solver runtime in seconds"),
    ]
    for key, val, desc in defaults:
        if not db.scalar(select(ApplicationSetting).where(ApplicationSetting.key == key)):
            db.add(ApplicationSetting(key=key, value=val, description=desc))

    db.add(
        ActivityLog(
            event_type="sample_data_loaded",
            message=f"Loaded sample dataset: {len(data['courses'])} courses, {len(data['instructors'])} instructors, {len(data['classrooms'])} classrooms.",
            severity="success",
        )
    )
    db.commit()

    summary = {
        "time_slots": len(data["time_slots"]),
        "student_sections": len(data["student_sections"]),
        "classrooms": len(data["classrooms"]),
        "instructors": len(data["instructors"]),
        "courses": len(data["courses"]),
    }
    logger.info("Sample dataset seeded: %s", summary)
    return summary
