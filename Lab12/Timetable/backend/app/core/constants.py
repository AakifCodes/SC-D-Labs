"""Named constants for the Smart University Timetable Generator."""
from __future__ import annotations

# Room types (FR03 / Constraint 6)
ROOM_TYPE_LECTURE = "Lecture Room"
ROOM_TYPE_LAB = "Laboratory"
SUPPORTED_ROOM_TYPES = (ROOM_TYPE_LECTURE, ROOM_TYPE_LAB)

# Default working days ordering
WEEKDAY_ORDER = {
    "Monday": 0,
    "Tuesday": 1,
    "Wednesday": 2,
    "Thursday": 3,
    "Friday": 4,
    "Saturday": 5,
    "Sunday": 6,
}
DEFAULT_WORKING_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

# Timetable version statuses
STATUS_DRAFT = "draft"
STATUS_VALID = "valid"
STATUS_INVALID = "invalid"
STATUS_APPROVED = "approved"
STATUS_INFEASIBLE = "infeasible"

# Solver constants
DEFAULT_SOLVER_TIME_LIMIT_SECONDS = 15.0
MIN_SOLVER_TIME_LIMIT_SECONDS = 1.0
MAX_SOLVER_TIME_LIMIT_SECONDS = 120.0
DEFAULT_STRATEGY = "balanced"

# Conflict types (Constraints 1–6)
CONFLICT_INSTRUCTOR = "instructor_conflict"
CONFLICT_CLASSROOM = "classroom_conflict"
CONFLICT_SECTION = "student_section_conflict"
CONFLICT_AVAILABILITY = "instructor_availability"
CONFLICT_CAPACITY = "classroom_capacity"
CONFLICT_LAB = "lab_requirement"

# Severity levels
SEVERITY_ERROR = "error"
SEVERITY_WARNING = "warning"
SEVERITY_INFO = "info"
SEVERITY_SUCCESS = "success"

# Time formatting
TIME_FORMAT_REGEX = r"^([01]\d|2[0-3]):[0-5]\d$"
MINUTES_PER_HOUR = 60

# Quality score bounds
MIN_QUALITY_SCORE = 0.0
MAX_QUALITY_SCORE = 100.0
