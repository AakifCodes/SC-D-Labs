"""CRUD endpoints for Sections, Classrooms, Instructors, Courses, and Time Slots."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.constants import ROOM_TYPE_LAB, WEEKDAY_ORDER
from app.core.exceptions import (
    DuplicateEntityError,
    NotFoundError,
    ReferentialIntegrityError,
    ValidationConflictError,
)
from app.database.session import get_db
from app.domain.entities import minutes_to_time_str, parse_time_to_minutes
from app.models import (
    Classroom,
    Course,
    Instructor,
    InstructorAvailability,
    StudentSection,
    TimeSlot,
)
from app.repositories import (
    ClassroomRepository,
    CourseRepository,
    InstructorRepository,
    SectionRepository,
    TimeSlotRepository,
)
from app.schemas import (
    AvailabilityRuleIn,
    BulkScheduleConfigRequest,
    ClassroomCreate,
    ClassroomOut,
    ClassroomUpdate,
    CourseCreate,
    CourseOut,
    CourseUpdate,
    InstructorCreate,
    InstructorOut,
    InstructorUpdate,
    SectionCreate,
    SectionOut,
    SectionUpdate,
    TimeSlotCreate,
    TimeSlotOut,
    TimeSlotUpdate,
)
from app.services.event_bus import build_event_bus

router = APIRouter(tags=["Entities"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _serialize_instructor(ins: Instructor) -> dict:
    rules = []
    unavail = 0
    pref = 0
    for r in sorted(
        ins.availability_rules,
        key=lambda x: (
            WEEKDAY_ORDER.get(x.time_slot.day, 99) if x.time_slot else 99,
            x.time_slot.start_time if x.time_slot else "",
        ),
    ):
        if not r.is_available:
            unavail += 1
        elif r.is_preferred:
            pref += 1
        rules.append({
            "time_slot_id": r.time_slot_id,
            "day": r.time_slot.day if r.time_slot else "",
            "start_time": r.time_slot.start_time if r.time_slot else "",
            "end_time": r.time_slot.end_time if r.time_slot else "",
            "label": r.time_slot.label if r.time_slot else "",
            "is_available": r.is_available,
            "is_preferred": r.is_preferred,
        })
    return {
        "id": ins.id,
        "employee_code": ins.employee_code,
        "name": ins.name,
        "email": ins.email,
        "department": ins.department,
        "max_daily_hours": ins.max_daily_hours,
        "created_at": ins.created_at,
        "assigned_courses": [
            {"id": c.id, "course_code": c.course_code, "title": c.title, "is_lab": c.is_lab}
            for c in ins.courses
        ],
        "availability_rules": rules,
        "unavailable_slot_count": unavail,
        "preferred_slot_count": pref,
    }


def _serialize_course(c: Course) -> dict:
    return {
        "id": c.id,
        "course_code": c.course_code,
        "title": c.title,
        "credit_hours": c.credit_hours,
        "weekly_sessions": c.weekly_sessions,
        "session_duration_minutes": c.session_duration_minutes,
        "is_lab": c.is_lab,
        "required_room_type": c.required_room_type,
        "instructor_id": c.instructor_id,
        "section_id": c.section_id,
        "created_at": c.created_at,
        "instructor_name": c.instructor.name if c.instructor else None,
        "section_code": c.section.code if c.section else None,
    }


# ---------------------------------------------------------------------------
# Student Sections
# ---------------------------------------------------------------------------
@router.get("/sections", response_model=list[SectionOut])
def list_sections(db: Session = Depends(get_db)):
    return SectionRepository(db).list_ordered()


@router.post("/sections", response_model=SectionOut, status_code=status.HTTP_201_CREATED)
def create_section(payload: SectionCreate, db: Session = Depends(get_db)):
    repo = SectionRepository(db)
    if repo.get_by_code(payload.code):
        raise DuplicateEntityError(f"Student section '{payload.code}' already exists.")
    sec = repo.add(StudentSection(**payload.model_dump()))
    build_event_bus(db).publish("section_created", f"Added section {sec.code} ({sec.student_count} students).", "info")
    db.commit()
    return sec


@router.put("/sections/{section_id}", response_model=SectionOut)
def update_section(section_id: int, payload: SectionUpdate, db: Session = Depends(get_db)):
    repo = SectionRepository(db)
    sec = repo.get_by_id(section_id)
    if not sec:
        raise NotFoundError("Student section", section_id)
    data = payload.model_dump(exclude_unset=True)
    if "code" in data and data["code"].lower() != sec.code.lower():
        if repo.get_by_code(data["code"]):
            raise DuplicateEntityError(f"Student section '{data['code']}' already exists.")
    for k, v in data.items():
        setattr(sec, k, v)
    db.commit()
    db.refresh(sec)
    return sec


@router.delete("/sections/{section_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_section(section_id: int, db: Session = Depends(get_db)):
    repo = SectionRepository(db)
    sec = repo.get_by_id(section_id)
    if not sec:
        raise NotFoundError("Student section", section_id)
    if repo.count_references(section_id) > 0:
        raise ReferentialIntegrityError(
            f"Cannot delete section '{sec.code}' while courses or timetable entries reference it."
        )
    repo.delete(sec)
    db.commit()


# ---------------------------------------------------------------------------
# Classrooms (FR03)
# ---------------------------------------------------------------------------
@router.get("/classrooms", response_model=list[ClassroomOut])
def list_classrooms(db: Session = Depends(get_db)):
    return ClassroomRepository(db).list_ordered()


@router.post("/classrooms", response_model=ClassroomOut, status_code=status.HTTP_201_CREATED)
def create_classroom(payload: ClassroomCreate, db: Session = Depends(get_db)):
    repo = ClassroomRepository(db)
    if repo.get_by_room_number(payload.room_number):
        raise DuplicateEntityError(f"Classroom '{payload.room_number}' already exists.")
    room = repo.add(Classroom(**payload.model_dump()))
    build_event_bus(db).publish("classroom_created", f"Added classroom {room.room_number} ({room.room_type}, cap {room.capacity}).", "info")
    db.commit()
    return room


@router.put("/classrooms/{classroom_id}", response_model=ClassroomOut)
def update_classroom(classroom_id: int, payload: ClassroomUpdate, db: Session = Depends(get_db)):
    repo = ClassroomRepository(db)
    room = repo.get_by_id(classroom_id)
    if not room:
        raise NotFoundError("Classroom", classroom_id)
    data = payload.model_dump(exclude_unset=True)
    if "room_number" in data and data["room_number"].lower() != room.room_number.lower():
        if repo.get_by_room_number(data["room_number"]):
            raise DuplicateEntityError(f"Classroom '{data['room_number']}' already exists.")
    for k, v in data.items():
        setattr(room, k, v)
    db.commit()
    db.refresh(room)
    return room


@router.delete("/classrooms/{classroom_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_classroom(classroom_id: int, db: Session = Depends(get_db)):
    repo = ClassroomRepository(db)
    room = repo.get_by_id(classroom_id)
    if not room:
        raise NotFoundError("Classroom", classroom_id)
    if repo.count_references(classroom_id) > 0:
        raise ReferentialIntegrityError(
            f"Cannot delete classroom '{room.room_number}' while timetable entries reference it."
        )
    repo.delete(room)
    db.commit()


# ---------------------------------------------------------------------------
# Instructors & Availability (FR02)
# ---------------------------------------------------------------------------
@router.get("/instructors", response_model=list[InstructorOut])
def list_instructors(db: Session = Depends(get_db)):
    return [_serialize_instructor(i) for i in InstructorRepository(db).list_with_details()]


@router.get("/instructors/{instructor_id}", response_model=InstructorOut)
def get_instructor(instructor_id: int, db: Session = Depends(get_db)):
    ins = InstructorRepository(db).get_with_details(instructor_id)
    if not ins:
        raise NotFoundError("Instructor", instructor_id)
    return _serialize_instructor(ins)


@router.post("/instructors", response_model=InstructorOut, status_code=status.HTTP_201_CREATED)
def create_instructor(payload: InstructorCreate, db: Session = Depends(get_db)):
    repo = InstructorRepository(db)
    if repo.get_by_code(payload.employee_code):
        raise DuplicateEntityError(f"Instructor code '{payload.employee_code}' already exists.")
    if payload.email and repo.get_by_email(payload.email):
        raise DuplicateEntityError(f"Instructor email '{payload.email}' already exists.")
    ins = repo.add(Instructor(**payload.model_dump()))
    build_event_bus(db).publish("instructor_created", f"Added instructor {ins.name}.", "info")
    db.commit()
    return _serialize_instructor(repo.get_with_details(ins.id))


@router.put("/instructors/{instructor_id}", response_model=InstructorOut)
def update_instructor(instructor_id: int, payload: InstructorUpdate, db: Session = Depends(get_db)):
    repo = InstructorRepository(db)
    ins = repo.get_by_id(instructor_id)
    if not ins:
        raise NotFoundError("Instructor", instructor_id)
    data = payload.model_dump(exclude_unset=True)
    if "employee_code" in data and data["employee_code"].lower() != ins.employee_code.lower():
        if repo.get_by_code(data["employee_code"]):
            raise DuplicateEntityError(f"Instructor code '{data['employee_code']}' already exists.")
    if data.get("email") and data["email"] != ins.email:
        if repo.get_by_email(data["email"]):
            raise DuplicateEntityError(f"Instructor email '{data['email']}' already exists.")
    for k, v in data.items():
        setattr(ins, k, v)
    db.commit()
    return _serialize_instructor(repo.get_with_details(instructor_id))


@router.put("/instructors/{instructor_id}/availability", response_model=InstructorOut)
def update_instructor_availability(
    instructor_id: int,
    rules: list[AvailabilityRuleIn],
    db: Session = Depends(get_db),
):
    repo = InstructorRepository(db)
    ins = repo.get_by_id(instructor_id)
    if not ins:
        raise NotFoundError("Instructor", instructor_id)
    valid_slot_ids = {s.id for s in TimeSlotRepository(db).list_all()}
    cleaned: list[tuple[int, bool, bool]] = []
    seen: set[int] = set()
    for r in rules:
        if r.time_slot_id in valid_slot_ids and r.time_slot_id not in seen:
            # Store only non-default overrides (unavailable or preferred)
            if not r.is_available or r.is_preferred:
                cleaned.append((r.time_slot_id, r.is_available, r.is_preferred))
            seen.add(r.time_slot_id)
    repo.replace_availability(instructor_id, cleaned)
    build_event_bus(db).publish("availability_updated", f"Updated availability rules for {ins.name}.", "info")
    db.commit()
    return _serialize_instructor(repo.get_with_details(instructor_id))


@router.delete("/instructors/{instructor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_instructor(instructor_id: int, db: Session = Depends(get_db)):
    repo = InstructorRepository(db)
    ins = repo.get_by_id(instructor_id)
    if not ins:
        raise NotFoundError("Instructor", instructor_id)
    if repo.count_references(instructor_id) > 0:
        raise ReferentialIntegrityError(
            f"Cannot delete instructor '{ins.name}' while courses or timetable entries reference them."
        )
    repo.delete(ins)
    db.commit()


# ---------------------------------------------------------------------------
# Courses (FR01)
# ---------------------------------------------------------------------------
@router.get("/courses", response_model=list[CourseOut])
def list_courses(search: str | None = Query(default=None), db: Session = Depends(get_db)):
    return [_serialize_course(c) for c in CourseRepository(db).list_with_relations(search=search)]


@router.post("/courses", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
def create_course(payload: CourseCreate, db: Session = Depends(get_db)):
    repo = CourseRepository(db)
    if repo.get_by_code(payload.course_code):
        raise DuplicateEntityError(f"Course code '{payload.course_code}' already exists.")
    if not InstructorRepository(db).get_by_id(payload.instructor_id):
        raise NotFoundError("Instructor", payload.instructor_id)
    if not SectionRepository(db).get_by_id(payload.section_id):
        raise NotFoundError("Student section", payload.section_id)
    data = payload.model_dump()
    if data["is_lab"]:
        data["required_room_type"] = ROOM_TYPE_LAB
    course = repo.add(Course(**data))
    build_event_bus(db).publish("course_created", f"Added course {course.course_code} — {course.title}.", "info")
    db.commit()
    return _serialize_course(repo.get_with_relations(course.id))


@router.put("/courses/{course_id}", response_model=CourseOut)
def update_course(course_id: int, payload: CourseUpdate, db: Session = Depends(get_db)):
    repo = CourseRepository(db)
    course = repo.get_by_id(course_id)
    if not course:
        raise NotFoundError("Course", course_id)
    data = payload.model_dump(exclude_unset=True)
    if "course_code" in data and data["course_code"].lower() != course.course_code.lower():
        if repo.get_by_code(data["course_code"]):
            raise DuplicateEntityError(f"Course code '{data['course_code']}' already exists.")
    if "instructor_id" in data and not InstructorRepository(db).get_by_id(data["instructor_id"]):
        raise NotFoundError("Instructor", data["instructor_id"])
    if "section_id" in data and not SectionRepository(db).get_by_id(data["section_id"]):
        raise NotFoundError("Student section", data["section_id"])
    for k, v in data.items():
        setattr(course, k, v)
    if course.is_lab:
        course.required_room_type = ROOM_TYPE_LAB
    db.commit()
    return _serialize_course(repo.get_with_relations(course_id))


@router.delete("/courses/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(course_id: int, db: Session = Depends(get_db)):
    repo = CourseRepository(db)
    course = repo.get_by_id(course_id)
    if not course:
        raise NotFoundError("Course", course_id)
    if repo.count_references(course_id) > 0:
        raise ReferentialIntegrityError(
            f"Cannot delete course '{course.course_code}' while timetable entries reference it. Delete old timetable versions first."
        )
    repo.delete(course)
    db.commit()


# ---------------------------------------------------------------------------
# Time Slots (FR04)
# ---------------------------------------------------------------------------
@router.get("/time-slots", response_model=list[TimeSlotOut])
def list_time_slots(db: Session = Depends(get_db)):
    return TimeSlotRepository(db).list_ordered()


@router.post("/time-slots", response_model=TimeSlotOut, status_code=status.HTTP_201_CREATED)
def create_time_slot(payload: TimeSlotCreate, db: Session = Depends(get_db)):
    repo = TimeSlotRepository(db)
    if repo.find_exact(payload.day, payload.start_time, payload.end_time):
        raise DuplicateEntityError(
            f"Time slot {payload.day} {payload.start_time}–{payload.end_time} already exists."
        )
    slot = repo.add(TimeSlot(**payload.model_dump()))
    db.commit()
    return slot


@router.put("/time-slots/{slot_id}", response_model=TimeSlotOut)
def update_time_slot(slot_id: int, payload: TimeSlotUpdate, db: Session = Depends(get_db)):
    repo = TimeSlotRepository(db)
    slot = repo.get_by_id(slot_id)
    if not slot:
        raise NotFoundError("Time slot", slot_id)
    data = payload.model_dump(exclude_unset=True)
    new_start = data.get("start_time", slot.start_time)
    new_end = data.get("end_time", slot.end_time)
    if parse_time_to_minutes(new_end) <= parse_time_to_minutes(new_start):
        raise ValidationConflictError("end_time must be strictly after start_time.")
    for k, v in data.items():
        setattr(slot, k, v)
    db.commit()
    db.refresh(slot)
    return slot


@router.delete("/time-slots/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_time_slot(slot_id: int, db: Session = Depends(get_db)):
    repo = TimeSlotRepository(db)
    slot = repo.get_by_id(slot_id)
    if not slot:
        raise NotFoundError("Time slot", slot_id)
    repo.delete(slot)
    db.commit()


@router.post("/time-slots/configure", response_model=list[TimeSlotOut])
def bulk_configure_slots(payload: BulkScheduleConfigRequest, db: Session = Depends(get_db)):
    """Regenerate the weekly scheduling grid from working days, duration, and break rules."""
    db.query(InstructorAvailability).delete()
    db.query(TimeSlot).delete()
    db.flush()

    created: list[TimeSlot] = []
    start_min = parse_time_to_minutes(payload.start_time)
    seen_days: list[str] = []
    for d in payload.working_days:
        name = d.strip().capitalize()
        if name and name not in seen_days:
            seen_days.append(name)

    for day in seen_days:
        cursor = start_min
        order = 1
        teaching_idx = 1
        for i in range(1, payload.slots_per_day + 1):
            end = cursor + payload.slot_duration_minutes
            if end >= 24 * 60:
                break
            slot = TimeSlot(
                day=day,
                start_time=minutes_to_time_str(cursor),
                end_time=minutes_to_time_str(end),
                label=f"Slot {teaching_idx}",
                is_break=False,
                slot_order=order,
            )
            db.add(slot)
            created.append(slot)
            cursor = end
            order += 1
            teaching_idx += 1

            if payload.include_break and i == payload.break_after_slot and i < payload.slots_per_day:
                b_end = cursor + payload.break_duration_minutes
                if b_end < 24 * 60:
                    brk = TimeSlot(
                        day=day,
                        start_time=minutes_to_time_str(cursor),
                        end_time=minutes_to_time_str(b_end),
                        label=payload.break_label,
                        is_break=True,
                        slot_order=order,
                    )
                    db.add(brk)
                    created.append(brk)
                    cursor = b_end
                    order += 1

    build_event_bus(db).publish(
        "schedule_configured",
        f"Configured {len(created)} slots across {', '.join(seen_days)}.",
        "info",
    )
    db.commit()
    return TimeSlotRepository(db).list_ordered()
