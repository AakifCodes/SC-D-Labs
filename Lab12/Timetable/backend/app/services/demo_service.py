"""Demo scenario service enabling one-click valid & invalid demonstration states."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.constants import SEVERITY_WARNING, STATUS_INVALID
from app.database.seed_data import load_sample_dataset
from app.models.timetable_entry import TimetableEntry
from app.models.timetable_version import TimetableVersion
from app.repositories import ClassroomRepository, CourseRepository, TimetableRepository
from app.services.domain_mapper import build_scheduling_context, entry_orm_to_domain
from app.services.event_bus import build_event_bus
from app.services.timetable_service import TimetableService
from app.validators import build_default_validator


class DemoService:
    """Provides repeatable valid and conflicting demonstration scenarios."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def reset_sample_data(self) -> dict:
        summary = load_sample_dataset(self.db, reset=True)
        return {"message": "Sample dataset restored cleanly.", "summary": summary}

    def create_conflict_demo_version(self, scenario: str = "all_conflicts") -> dict:
        """Create an intentionally conflicting timetable version to demonstrate FR08."""
        tt_service = TimetableService(self.db)
        courses = CourseRepository(self.db).list_with_relations()
        rooms = ClassroomRepository(self.db).list_ordered()
        if len(courses) < 3 or len(rooms) < 2:
            load_sample_dataset(self.db, reset=True)
            courses = CourseRepository(self.db).list_with_relations()
            rooms = ClassroomRepository(self.db).list_ordered()

        lab_course = next((c for c in courses if c.is_lab), courses[0])
        lecture_courses = [c for c in courses if not c.is_lab]
        small_room = min(rooms, key=lambda r: r.capacity)
        lecture_room = next((r for r in rooms if r.room_type == "Lecture Room"), rooms[0])
        c1 = lecture_courses[0]
        c2 = lecture_courses[1] if len(lecture_courses) > 1 else c1
        c3 = lecture_courses[2] if len(lecture_courses) > 2 else c1

        TimetableRepository(self.db).set_active_version(-1)
        version = TimetableVersion(
            name=f"Demo Conflict Scenario ({scenario})",
            description=(
                "Intentionally contains instructor, classroom, student section, partial-overlap, "
                "capacity, and laboratory room conflicts to demonstrate independent validation."
            ),
            status=STATUS_INVALID,
            strategy="demo_invalid",
            solver_status="DEMO_CONFLICTS",
            solve_time_ms=0.0,
            quality_score=15.0,
            conflict_count=0,
            is_active=True,
            is_approved=False,
        )
        self.db.add(version)
        self.db.flush()

        # Deliberate conflicts covering Constraints 1-6 + partial overlap (09:00-11:00 vs 10:00-11:00)
        demo_entries = [
            # Same room + partial overlap (08:30-10:30 overlaps 09:30-10:30)
            TimetableEntry(
                version_id=version.id,
                course_id=lab_course.id,
                instructor_id=lab_course.instructor_id,
                classroom_id=lecture_room.id,  # C6: Lab in Lecture Room!
                section_id=lab_course.section_id,
                session_number=1,
                day="Monday",
                start_time="08:30",
                end_time="10:30",
                is_manual_override=True,
                notes="Demo: Lab in lecture room + partial overlap",
            ),
            TimetableEntry(
                version_id=version.id,
                course_id=c1.id,
                instructor_id=lab_course.instructor_id,  # C1: Instructor overlap!
                classroom_id=lecture_room.id,  # C2: Classroom overlap!
                section_id=lab_course.section_id,  # C3: Section overlap!
                session_number=1,
                day="Monday",
                start_time="09:30",
                end_time="10:30",
                is_manual_override=True,
                notes="Demo: Partial overlap with 08:30-10:30 session",
            ),
            # C5: Small classroom capacity violation
            TimetableEntry(
                version_id=version.id,
                course_id=c2.id,
                instructor_id=c2.instructor_id,
                classroom_id=small_room.id,
                section_id=c2.section_id,
                session_number=1,
                day="Tuesday",
                start_time="09:30",
                end_time="10:30",
                is_manual_override=True,
                notes="Demo: Room capacity too small",
            ),
            # C4: Likely unavailable slot (Friday 13:30-14:30 for INS-001)
            TimetableEntry(
                version_id=version.id,
                course_id=c3.id,
                instructor_id=c3.instructor_id,
                classroom_id=lecture_room.id,
                section_id=c3.section_id,
                session_number=1,
                day="Friday",
                start_time="13:30",
                end_time="14:30",
                is_manual_override=True,
                notes="Demo: Placed during instructor unavailable/preferred check slot",
            ),
        ]
        for entry in demo_entries:
            self.db.add(entry)
        self.db.flush()

        # Run real independent validator
        context = build_scheduling_context(self.db)
        report = build_default_validator().validate([entry_orm_to_domain(e) for e in demo_entries], context)
        version.conflict_count = report.conflict_count
        build_event_bus(self.db).publish(
            "demo_conflicts_created",
            f"Created conflict demonstration scenario with {report.conflict_count} detected conflicts.",
            SEVERITY_WARNING,
        )
        self.db.commit()
        return tt_service.get_version_detail(version.id)
