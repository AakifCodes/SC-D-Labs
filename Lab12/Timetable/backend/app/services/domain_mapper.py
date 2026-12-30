"""Maps SQLAlchemy ORM records into pure domain entities for scheduling & validation."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.domain.entities import (
    ClassroomDomain,
    CourseDomain,
    InstructorDomain,
    SchedulingContext,
    StudentSectionDomain,
    TimeSlotDomain,
    TimetableEntryDomain,
)
from app.models.timetable_entry import TimetableEntry
from app.repositories import (
    ClassroomRepository,
    CourseRepository,
    InstructorRepository,
    SectionRepository,
    TimeSlotRepository,
)


def build_scheduling_context(db: Session) -> SchedulingContext:
    """Load all scheduling entities from SQLite into a pure SchedulingContext."""
    sections_orm = SectionRepository(db).list_ordered()
    rooms_orm = ClassroomRepository(db).list_ordered()
    instructors_orm = InstructorRepository(db).list_with_details()
    courses_orm = CourseRepository(db).list_with_relations()
    slots_orm = TimeSlotRepository(db).list_ordered()

    sections = {
        s.id: StudentSectionDomain(id=s.id, code=s.code, name=s.name, student_count=s.student_count)
        for s in sections_orm
    }
    classrooms = {
        r.id: ClassroomDomain(
            id=r.id,
            room_number=r.room_number,
            capacity=r.capacity,
            room_type=r.room_type,
            is_available=r.is_available,
        )
        for r in rooms_orm
    }
    instructors: dict[int, InstructorDomain] = {}
    for ins in instructors_orm:
        unavail = {rule.time_slot_id for rule in ins.availability_rules if not rule.is_available}
        pref = {rule.time_slot_id for rule in ins.availability_rules if rule.is_available and rule.is_preferred}
        instructors[ins.id] = InstructorDomain(
            id=ins.id,
            employee_code=ins.employee_code,
            name=ins.name,
            unavailable_slot_ids=unavail,
            preferred_slot_ids=pref,
            max_daily_hours=ins.max_daily_hours,
        )
    courses = {
        c.id: CourseDomain(
            id=c.id,
            course_code=c.course_code,
            title=c.title,
            credit_hours=c.credit_hours,
            weekly_sessions=c.weekly_sessions,
            session_duration_minutes=c.session_duration_minutes,
            is_lab=c.is_lab,
            required_room_type=c.required_room_type,
            instructor_id=c.instructor_id,
            section_id=c.section_id,
        )
        for c in courses_orm
    }
    time_slots = [
        TimeSlotDomain(
            id=t.id,
            day=t.day,
            start_time=t.start_time,
            end_time=t.end_time,
            label=t.label,
            is_break=t.is_break,
            slot_order=t.slot_order,
        )
        for t in slots_orm
    ]
    return SchedulingContext(
        courses=courses,
        instructors=instructors,
        classrooms=classrooms,
        sections=sections,
        time_slots=time_slots,
    )


def entry_orm_to_domain(entry: TimetableEntry) -> TimetableEntryDomain:
    return TimetableEntryDomain(
        id=entry.id,
        course_id=entry.course_id,
        instructor_id=entry.instructor_id,
        classroom_id=entry.classroom_id,
        section_id=entry.section_id,
        session_number=entry.session_number,
        day=entry.day,
        start_time=entry.start_time,
        end_time=entry.end_time,
        is_manual_override=entry.is_manual_override,
        notes=entry.notes,
    )
