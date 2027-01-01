# Requirements Analysis — Smart University Timetable Generator

## 1. Problem Statement

University departments spend substantial administrative effort every semester building weekly class timetables across dozens of courses, instructors, lecture halls, specialized laboratories, and student sections. Manual scheduling using spreadsheets frequently introduces subtle, high-impact errors:

- Instructors assigned to teach two classes at overlapping times.
- Multiple classes booked into the same classroom simultaneously.
- Student sections scheduled for overlapping courses.
- Classes placed outside an instructor's declared availability windows.
- Student cohorts placed in rooms whose seating capacity is too small.
- Laboratory courses assigned to standard lecture rooms lacking specialized equipment.

Furthermore, even conflict-free timetables may be poor in quality—leaving excessive idle gaps between student classes, clustering too many sessions on one day, or ignoring instructor preferences. The **Smart University Timetable Generator** solves this NP-hard combinatorial scheduling problem by combining a constraint-programming solver (Google OR-Tools CP-SAT), an independent rule-based conflict validator, persistent relational storage, a modern web dashboard, and a human-in-the-loop AI timetable assistant.

## 2. Project Objectives

1. **Automate timetable construction** using constraint satisfaction and optimization (OR-Tools CP-SAT) across configurable working days and time intervals.
2. **Guarantee schedule validity** through an independent conflict-validation engine that evaluates every hard constraint including partial time-interval overlaps.
3. **Prevent invalid persistence or approval** by blocking invalid manual edits and disallowing approval of schedules containing conflicts.
4. **Optimize timetable quality** using configurable soft-constraint weights (gap reduction, preferred slots, balanced weekly distribution, classroom utilization).
5. **Provide human-in-the-loop AI assistance** with structured proposals, independent backend validation, explicit confirmation, and a clearly labeled offline fallback mode.
6. **Ensure academic rigor & maintainability** via OOP/SOLID architecture, unit and frontend testing, refactoring documentation, benchmarking, Git hygiene, and Windows executable packaging.

## 3. System Actors

| Actor | Description | Primary Responsibilities |
|---|---|---|
| **Administrator** | Authenticated `admin` account provisioned once during initial setup | Manage courses, instructors, rooms, sections, and slots; generate, edit, validate, approve and restore schedules; configure and export the application |
| **Student / Teacher (Viewer)** | Authenticated, self-registered `viewer` account with read-only permissions | Inspect the dashboard, weekly timetables, and conflict reports; download CSV/PDF exports |
| **Unauthenticated visitor** | User without an active sign-in session | Sign in or create a viewer account; public registration cannot grant administrator access |
| **OR-Tools CP-SAT Solver** | Automated scheduling subsystem | Builds and solves the constraint model with hard constraints and soft optimization objectives |
| **Conflict Validation Engine** | Independent verification subsystem | Validates generated, edited, or AI-proposed timetables against all six hard constraints |
| **AI Provider / Fallback Adapter** | External LLM API or local rule-based fallback | Translates natural language requests into structured timetable action proposals (never bypasses validation) |

## 4. Functional Requirements (FR01–FR10)

| ID | Title | Description | Acceptance Criteria |
|---|---|---|---|
| **FR01** | Manage Courses | Full CRUD for courses with code, title, credit hours, weekly sessions, session duration, lab requirement, required room type, assigned instructor, and assigned student section. | Create, view, search, update, delete persist in SQLite; invalid durations or missing references are rejected. |
| **FR02** | Manage Instructors | Full CRUD for instructors, course assignments, and availability windows (available/unavailable/preferred per day and slot). | Availability changes immediately affect scheduling and conflict validation. |
| **FR03** | Manage Classrooms | Full CRUD for classrooms with room number, building, capacity, room type (`Lecture Room` / `Laboratory`), and availability flag. | Unavailable rooms cannot be assigned; capacity and type constraints enforced. |
| **FR04** | Define Scheduling Slots | Configure working days, daily time slots, slot duration, break periods, additional days/slots. Defaults to Mon–Fri with ≥ 4 schedulable slots per day. | Breaks excluded from assignment; overlapping intervals accurately detected. |
| **FR05** | Generate Timetable Automatically | Generate a weekly timetable via OR-Tools CP-SAT respecting all hard constraints and optimizing soft constraints, supporting repeated sessions and multi-slot durations. | Reports solver status (`OPTIMAL`, `FEASIBLE`, `INFEASIBLE`), diagnostics, runtime, and quality score comparison. |
| **FR06** | View Timetable | Calendar/grid weekly views filterable by overall week, instructor, classroom, and student section. | Each cell shows course, instructor, classroom, section, day, start time, and end time. |
| **FR07** | Edit Timetable | Manually modify day, time, classroom, or instructor for an existing timetable entry. | Runs independent validation before commit; rejects invalid edits with detailed conflict explanations; accepts valid edits. |
| **FR08** | Validate Timetable | Dedicated backend validation layer checking all 6 hard constraints and partial time overlaps. | Produces structured report with severity, entity IDs, and resolution hints; blocks approval when invalid. |
| **FR09** | Save and Export Timetable | Save versioned timetables, retrieve history, restore valid versions, approve valid versions, export CSV and PDF. | Data persists across restarts; only valid timetables can be marked `Approved`. |
| **FR10** | Authentication and Roles | Secure email/password sign-in, viewer-only public sign-up, and provisioned admin accounts. | Anonymous business API requests return `401`; viewer mutations return `403`; signing out revokes the active session. |

## 5. Non-Functional Requirements

- **Reliability & Integrity**: Database operations use SQLAlchemy transactions with foreign-key enforcement (`PRAGMA foreign_keys=ON`). Invalid timetables cannot be approved.
- **Performance**: Sample dataset (10 courses, 17 sessions) solves in under 2 seconds; solver enforces a configurable time limit (`SOLVER_TIME_LIMIT_SECONDS`).
- **Usability**: Clean, responsive dashboard with sidebar navigation, empty states, loading indicators, accessible labels, and confirmation dialogs for destructive actions.
- **Maintainability**: Modular OOP backend following SOLID principles and documented design patterns; PEP 8 and typed Python code.
- **Security & Privacy**: Salted PBKDF2 password hashes, expiring/revocable bearer sessions, admin-only write authorization enforced by the API, configurable first-run demo accounts, Pydantic input validation, and explicit CORS configuration.
- **Portability & Packaging**: Production React build served directly by FastAPI and packaged via PyInstaller into a Windows `.exe` storing persistent SQLite data in a writable user-data directory.
- **Offline Resilience**: Full application functionality (including clearly labeled AI Demo/Fallback mode) without an external LLM API key.

## 6. Assumptions

1. A single academic week repeats consistently across the semester.
2. Each course is linked to one primary instructor and one student section (cross-listed sections can be represented as separate course rows or extended in future versions).
3. Time intervals are measured in minutes from midnight (e.g., `08:30` = 510, `10:30` = 630) within a single day; sessions do not cross midnight or lunch breaks.
4. Default slot granularity is 60 minutes, while multi-slot sessions (e.g., 120-minute labs) span contiguous non-break slots.
5. Student/teacher viewer registration is public; administrator accounts are provisioned during initial setup and are never created by public sign-up.
6. External LLM calls are optional; no internet connection is required for core scheduling or fallback assistant usage.

## 7. Scheduling Constraints

### Hard Constraints (Must Never Be Violated)

| # | Constraint | Formal Rule |
|---|---|---|
| **C1** | **Instructor Conflict** | For any two distinct entries $e_1, e_2$ on the same day with $\text{instructor}(e_1) = \text{instructor}(e_2)$, intervals $[s_1, t_1)$ and $[s_2, t_2)$ must not overlap: $\neg(s_1 < t_2 \land s_2 < t_1)$. |
| **C2** | **Classroom Conflict** | Same non-overlap rule when $\text{classroom}(e_1) = \text{classroom}(e_2)$. |
| **C3** | **Student Section Conflict** | Same non-overlap rule when $\text{section}(e_1) = \text{section}(e_2)$. |
| **C4** | **Instructor Availability** | Every slot covered by entry $e$'s interval must be marked available for $\text{instructor}(e)$. |
| **C5** | **Classroom Capacity** | $\text{capacity}(\text{classroom}(e)) \ge \text{student\_count}(\text{section}(e))$. |
| **C6** | **Laboratory Requirement** | If $\text{is\_lab}(\text{course}(e)) = \text{true}$, then $\text{room\_type}(\text{classroom}(e)) = \text{"Laboratory"}$. (Also checks `required_room_type` matching and room `is_available = true`.) |

### Soft Constraints (Optimization Objectives)

1. **Minimize Student Section Gaps**: Penalize idle slots between consecutive classes for the same section on the same day.
2. **Minimize Instructor Gaps**: Penalize idle waiting periods between an instructor's classes on the same day.
3. **Honor Instructor Preferred Slots**: Reward placing classes in slots marked `preferred` by the instructor.
4. **Distribute Weekly Load**: Avoid repeating multiple sessions of the same course on the same day and discourage overloading a single day.
5. **Room Capacity Fit**: Slightly prefer right-sized classrooms over massively oversized rooms to preserve large halls for large sections.

## 8. System Limitations

- No SSO, email verification, password reset, or user-administration interface; viewer accounts are created through public sign-up.
- The sample administrator and viewer credentials are public local-demo defaults. Replace them before distributing the application; initial credentials only apply when an account with that email does not already exist.
- Assumes a fixed weekly pattern without date-specific holidays or mid-semester swaps.
- Does not model student-level elective conflicts across arbitrary individual registrations—conflicts are enforced at the section level.
- Fallback AI mode uses deterministic natural-language parsing/heuristics rather than semantic LLM reasoning.
- Real LLM API calls depend on user-supplied credentials, network access, and third-party rate limits.

## 9. Expected System Behavior

- **Startup**: Initializes SQLite schema (via SQLAlchemy/Alembic) and seeds sample data if the database is empty.
- **Generation**: Validates input completeness before invoking CP-SAT; returns clear diagnostics if inputs are insufficient or infeasible.
- **Manual Editing**: Every proposed change is validated against the full snapshot of existing entries before saving; invalid edits return HTTP 409/422 with conflict details and leave persisted state unchanged.
- **Approval & Export**: Only schedules with zero hard-constraint violations can be approved. CSV and PDF exports reflect the selected version verbatim.
