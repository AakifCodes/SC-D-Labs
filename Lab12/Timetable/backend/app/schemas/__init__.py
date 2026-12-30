"""Pydantic request/response schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.constants import (
    DEFAULT_SOLVER_TIME_LIMIT_SECONDS,
    DEFAULT_STRATEGY,
    MAX_SOLVER_TIME_LIMIT_SECONDS,
    MIN_SOLVER_TIME_LIMIT_SECONDS,
    ROOM_TYPE_LAB,
    ROOM_TYPE_LECTURE,
    SUPPORTED_ROOM_TYPES,
)
from app.domain.entities import parse_time_to_minutes


# ---------------------------------------------------------------------------
# Student Sections (FR01/FR05)
# ---------------------------------------------------------------------------
class SectionBase(BaseModel):
    code: str = Field(..., min_length=2, max_length=30)
    name: str = Field(..., min_length=2, max_length=120)
    department: str = Field(default="General", max_length=100)
    semester: int = Field(default=1, ge=1, le=12)
    student_count: int = Field(..., gt=0, le=500)


class SectionCreate(SectionBase):
    pass


class SectionUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=2, max_length=30)
    name: str | None = Field(default=None, min_length=2, max_length=120)
    department: str | None = Field(default=None, max_length=100)
    semester: int | None = Field(default=None, ge=1, le=12)
    student_count: int | None = Field(default=None, gt=0, le=500)


class SectionOut(SectionBase):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Classrooms (FR03)
# ---------------------------------------------------------------------------
class ClassroomBase(BaseModel):
    room_number: str = Field(..., min_length=2, max_length=40)
    building: str = Field(default="Main Block", max_length=100)
    capacity: int = Field(..., gt=0, le=1000)
    room_type: str = Field(default=ROOM_TYPE_LECTURE)
    is_available: bool = True

    @field_validator("room_type")
    @classmethod
    def validate_room_type(cls, v: str) -> str:
        if v not in SUPPORTED_ROOM_TYPES:
            raise ValueError(f"room_type must be one of {SUPPORTED_ROOM_TYPES}.")
        return v


class ClassroomCreate(ClassroomBase):
    pass


class ClassroomUpdate(BaseModel):
    room_number: str | None = Field(default=None, min_length=2, max_length=40)
    building: str | None = Field(default=None, max_length=100)
    capacity: int | None = Field(default=None, gt=0, le=1000)
    room_type: str | None = None
    is_available: bool | None = None

    @field_validator("room_type")
    @classmethod
    def validate_room_type(cls, v: str | None) -> str | None:
        if v is not None and v not in SUPPORTED_ROOM_TYPES:
            raise ValueError(f"room_type must be one of {SUPPORTED_ROOM_TYPES}.")
        return v


class ClassroomOut(ClassroomBase):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Time Slots (FR04)
# ---------------------------------------------------------------------------
class TimeSlotBase(BaseModel):
    day: str = Field(..., min_length=3, max_length=20)
    start_time: str = Field(..., pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    end_time: str = Field(..., pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    label: str = Field(default="Slot", max_length=60)
    is_break: bool = False
    slot_order: int = Field(default=1, ge=1)

    @model_validator(mode="after")
    def check_time_order(self) -> TimeSlotBase:
        if parse_time_to_minutes(self.end_time) <= parse_time_to_minutes(self.start_time):
            raise ValueError("end_time must be strictly after start_time.")
        return self


class TimeSlotCreate(TimeSlotBase):
    pass


class TimeSlotUpdate(BaseModel):
    day: str | None = Field(default=None, min_length=3, max_length=20)
    start_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    end_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    label: str | None = Field(default=None, max_length=60)
    is_break: bool | None = None
    slot_order: int | None = Field(default=None, ge=1)


class BulkScheduleConfigRequest(BaseModel):
    working_days: list[str] = Field(..., min_length=1)
    start_time: str = Field(default="08:30", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    slot_duration_minutes: int = Field(default=60, ge=30, le=180)
    slots_per_day: int = Field(default=6, ge=4, le=12)
    include_break: bool = True
    break_after_slot: int = Field(default=4, ge=1, le=10)
    break_duration_minutes: int = Field(default=60, ge=15, le=120)
    break_label: str = Field(default="Lunch Break", max_length=60)


class TimeSlotOut(TimeSlotBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# Instructors & Availability (FR02)
# ---------------------------------------------------------------------------
class AvailabilityRuleIn(BaseModel):
    time_slot_id: int
    is_available: bool = True
    is_preferred: bool = False


class AvailabilityRuleOut(BaseModel):
    time_slot_id: int
    day: str
    start_time: str
    end_time: str
    label: str
    is_available: bool
    is_preferred: bool


class InstructorBase(BaseModel):
    employee_code: str = Field(..., min_length=2, max_length=30)
    name: str = Field(..., min_length=2, max_length=120)
    email: str | None = Field(default=None, max_length=150)
    department: str = Field(default="General", max_length=100)
    max_daily_hours: int = Field(default=6, ge=1, le=12)


class InstructorCreate(InstructorBase):
    pass


class InstructorUpdate(BaseModel):
    employee_code: str | None = Field(default=None, min_length=2, max_length=30)
    name: str | None = Field(default=None, min_length=2, max_length=120)
    email: str | None = Field(default=None, max_length=150)
    department: str | None = Field(default=None, max_length=100)
    max_daily_hours: int | None = Field(default=None, ge=1, le=12)


class InstructorOut(InstructorBase):
    id: int
    created_at: datetime
    assigned_courses: list[dict[str, Any]] = Field(default_factory=list)
    availability_rules: list[AvailabilityRuleOut] = Field(default_factory=list)
    unavailable_slot_count: int = 0
    preferred_slot_count: int = 0


# ---------------------------------------------------------------------------
# Courses (FR01)
# ---------------------------------------------------------------------------
class CourseBase(BaseModel):
    course_code: str = Field(..., min_length=2, max_length=30)
    title: str = Field(..., min_length=2, max_length=160)
    credit_hours: int = Field(default=3, ge=1, le=8)
    weekly_sessions: int = Field(default=2, ge=1, le=10)
    session_duration_minutes: int = Field(default=60, ge=30, le=240)
    is_lab: bool = False
    required_room_type: str = Field(default=ROOM_TYPE_LECTURE)
    instructor_id: int
    section_id: int

    @model_validator(mode="after")
    def sync_lab_room_type(self) -> CourseBase:
        if self.is_lab:
            self.required_room_type = ROOM_TYPE_LAB
        elif self.required_room_type not in SUPPORTED_ROOM_TYPES:
            raise ValueError(f"required_room_type must be one of {SUPPORTED_ROOM_TYPES}.")
        return self


class CourseCreate(CourseBase):
    pass


class CourseUpdate(BaseModel):
    course_code: str | None = Field(default=None, min_length=2, max_length=30)
    title: str | None = Field(default=None, min_length=2, max_length=160)
    credit_hours: int | None = Field(default=None, ge=1, le=8)
    weekly_sessions: int | None = Field(default=None, ge=1, le=10)
    session_duration_minutes: int | None = Field(default=None, ge=30, le=240)
    is_lab: bool | None = None
    required_room_type: str | None = None
    instructor_id: int | None = None
    section_id: int | None = None


class CourseOut(CourseBase):
    id: int
    created_at: datetime
    instructor_name: str | None = None
    section_code: str | None = None


# ---------------------------------------------------------------------------
# Timetable & Validation (FR05–FR09)
# ---------------------------------------------------------------------------
class GenerateTimetableRequest(BaseModel):
    name: str = Field(default="", max_length=120)
    description: str = Field(default="", max_length=500)
    strategy: str = Field(default=DEFAULT_STRATEGY)
    time_limit_seconds: float = Field(
        default=DEFAULT_SOLVER_TIME_LIMIT_SECONDS,
        ge=MIN_SOLVER_TIME_LIMIT_SECONDS,
        le=MAX_SOLVER_TIME_LIMIT_SECONDS,
    )
    compute_baseline: bool = True


class TimetableEntryOut(BaseModel):
    id: int
    version_id: int
    course_id: int
    course_code: str
    course_title: str
    is_lab: bool
    instructor_id: int
    instructor_name: str
    classroom_id: int
    room_number: str
    room_type: str
    room_capacity: int
    section_id: int
    section_code: str
    student_count: int
    session_number: int
    day: str
    start_time: str
    end_time: str
    is_manual_override: bool
    notes: str | None = None


class TimetableEntryEditRequest(BaseModel):
    day: str | None = None
    start_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    end_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    classroom_id: int | None = None
    instructor_id: int | None = None
    notes: str | None = Field(default=None, max_length=255)


class ConflictOut(BaseModel):
    conflict_type: str
    severity: str
    message: str
    entry_ids: list[int] = Field(default_factory=list)
    day: str | None = None
    time_range: str | None = None
    course_codes: list[str] = Field(default_factory=list)
    instructor_name: str | None = None
    room_number: str | None = None
    section_code: str | None = None
    suggestion: str = ""


class ValidationReportOut(BaseModel):
    is_valid: bool
    conflict_count: int
    conflicts: list[ConflictOut] = Field(default_factory=list)
    checked_rules: list[str] = Field(default_factory=list)


class TimetableVersionSummaryOut(BaseModel):
    id: int
    name: str
    description: str | None = None
    status: str
    strategy: str
    solver_status: str
    solve_time_ms: float
    quality_score: float
    baseline_score: float | None = None
    conflict_count: int
    entry_count: int = 0
    is_active: bool
    is_approved: bool
    created_at: datetime
    updated_at: datetime


class TimetableVersionDetailOut(TimetableVersionSummaryOut):
    entries: list[TimetableEntryOut] = Field(default_factory=list)
    validation: ValidationReportOut | None = None
    quality_metrics: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# AI Assistant
# ---------------------------------------------------------------------------
class AIRequest(BaseModel):
    prompt: str = Field(..., min_length=3, max_length=1000)
    version_id: int | None = None


class AIApplyRequest(BaseModel):
    proposal_id: str
    confirmed: bool = True


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
class SettingUpdate(BaseModel):
    value: str
    description: str | None = None
