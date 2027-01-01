# Data Design — Smart University Timetable Generator

## 1. Overview

The application uses **SQLite** (`smart_timetable.db`) accessed through **SQLAlchemy 2.0 ORM** and versioned with **Alembic** migrations. Foreign-key enforcement is explicitly enabled on every SQLite connection via `PRAGMA foreign_keys=ON`.

When packaged as a Windows executable, the database file is stored in a writable user-data directory (`%LOCALAPPDATA%\SmartTimetable\smart_timetable.db`) so persistent data is never lost inside a temporary PyInstaller extraction folder.

## 2. Entity Relationship Summary

See the accompanying [database ER diagram](er_diagram.png) and its [editable PlantUML source](er_diagram.puml).

- One `student_sections` row relates to many `courses` (`1:N`).
- One `instructors` row relates to many `courses` (`1:N`).
- One `instructors` row relates to many `instructor_availability` rows (`1:N`).
- One `time_slots` row relates to many `instructor_availability` rows (`1:N`).
- One `timetable_versions` row contains many `timetable_entries` (`1:N`, cascade delete).
- Each `timetable_entries` row references one `course`, one `instructor`, one `classroom`, and one `student_section` (`N:1` each). Time intervals (`day`, `start_time`, `end_time`) are stored directly as discrete interval strings (e.g., `08:30`, `10:30`) to support multi-slot sessions and partial overlap checks cleanly.

## 3. Database Schema

Authentication adds two tables to the existing scheduling tables. Accounts retain a restricted `admin` or `viewer` role; the administrator and example viewer are provisioned only when their configured emails are absent. Public sign-up always sets the role to `viewer`. The application stores PBKDF2 password hashes and SHA-256 digests of random, 12-hour bearer-session tokens; the plaintext session token is returned only to the client and can be individually revoked on sign-out.

### 3.1 `users`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Surrogate identifier |
| `name` | VARCHAR(120) | NOT NULL | Display name |
| `email` | VARCHAR(254) | UNIQUE, NOT NULL, INDEX | Normalized sign-in email |
| `password_hash` | VARCHAR(256) | NOT NULL | Salted PBKDF2-HMAC-SHA256 password hash; never the plaintext password |
| `role` | VARCHAR(20) | CHECK (`admin` or `viewer`) | Server-authorized role |
| `is_active` | BOOLEAN | NOT NULL | Blocks sign-in for disabled accounts |
| `created_at` | DATETIME | NOT NULL | Account creation time |

### 3.2 `auth_sessions`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Surrogate identifier |
| `user_id` | INTEGER | FK → `users.id` ON DELETE CASCADE, INDEX | Account that owns the session |
| `token_hash` | VARCHAR(64) | UNIQUE, NOT NULL, INDEX | SHA-256 digest of the random bearer token |
| `expires_at` | DATETIME | NOT NULL, INDEX | Session expiration (12 hours after sign-in) |
| `created_at` | DATETIME | NOT NULL | Session creation time |

Public viewer registration cannot set a role; API write requests check the authenticated database role regardless of frontend visibility. Migration `0002_add_authentication` adds the account and session tables without changing or deleting existing scheduling data.

### 3.3 `student_sections`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Surrogate identifier |
| `code` | VARCHAR(30) | UNIQUE, NOT NULL, INDEX | Section code (e.g., `SE-4A`) |
| `name` | VARCHAR(120) | NOT NULL | Display name |
| `department` | VARCHAR(100) | NOT NULL, DEFAULT `'General'` | Academic department |
| `semester` | INTEGER | NOT NULL, DEFAULT `1` | Semester number (1–12) |
| `student_count` | INTEGER | NOT NULL, CHECK `> 0` | Number of enrolled students |
| `created_at` | DATETIME | NOT NULL | Creation timestamp |

### 3.4 `instructors`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Surrogate identifier |
| `employee_code` | VARCHAR(30) | UNIQUE, NOT NULL, INDEX | Unique instructor code (e.g., `INS-001`) |
| `name` | VARCHAR(120) | NOT NULL | Full name |
| `email` | VARCHAR(150) | UNIQUE, NULLABLE | Institutional email |
| `department` | VARCHAR(100) | NOT NULL, DEFAULT `'General'` | Home department |
| `max_daily_hours` | INTEGER | NOT NULL, DEFAULT `6` | Soft/guidance max daily teaching load |
| `created_at` | DATETIME | NOT NULL | Creation timestamp |

### 3.5 `classrooms`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Surrogate identifier |
| `room_number` | VARCHAR(40) | UNIQUE, NOT NULL, INDEX | Room code (e.g., `R-101`, `LAB-1`) |
| `building` | VARCHAR(100) | NOT NULL, DEFAULT `'Main Block'` | Building name |
| `capacity` | INTEGER | NOT NULL, CHECK `> 0` | Seating capacity |
| `room_type` | VARCHAR(30) | NOT NULL, INDEX | `'Lecture Room'` or `'Laboratory'` |
| `is_available` | BOOLEAN | NOT NULL, DEFAULT `TRUE` | Operational availability flag |
| `created_at` | DATETIME | NOT NULL | Creation timestamp |

### 3.6 `courses`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Surrogate identifier |
| `course_code` | VARCHAR(30) | UNIQUE, NOT NULL, INDEX | Course code (e.g., `SE201L`) |
| `title` | VARCHAR(160) | NOT NULL | Course title |
| `credit_hours` | INTEGER | NOT NULL, CHECK `>= 1` | Academic credit hours |
| `weekly_sessions` | INTEGER | NOT NULL, CHECK `>= 1` | Required sessions per week |
| `session_duration_minutes` | INTEGER | NOT NULL, CHECK `>= 15` | Duration per session (e.g., `60`, `120`) |
| `is_lab` | BOOLEAN | NOT NULL, DEFAULT `FALSE` | Whether lab facility is mandatory |
| `required_room_type` | VARCHAR(30) | NOT NULL | `'Lecture Room'` or `'Laboratory'` |
| `instructor_id` | INTEGER | FK → `instructors.id`, NOT NULL, INDEX | Assigned instructor |
| `section_id` | INTEGER | FK → `student_sections.id`, NOT NULL, INDEX | Assigned student section |
| `created_at` | DATETIME | NOT NULL | Creation timestamp |

### 3.7 `time_slots`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Surrogate identifier |
| `day` | VARCHAR(20) | NOT NULL, INDEX | Day name (e.g., `Monday`) |
| `start_time` | VARCHAR(5) | NOT NULL | 24h `HH:MM` start time |
| `end_time` | VARCHAR(5) | NOT NULL | 24h `HH:MM` end time |
| `label` | VARCHAR(60) | NOT NULL | Display label (`Slot 1`, `Lunch Break`) |
| `is_break` | BOOLEAN | NOT NULL, DEFAULT `FALSE` | Excluded from scheduling when `TRUE` |
| `slot_order` | INTEGER | NOT NULL, DEFAULT `1` | Sort order within the day |
| — | — | UNIQUE(`day`, `start_time`, `end_time`) | Prevent duplicate slot definitions |

### 3.8 `instructor_availability`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Surrogate identifier |
| `instructor_id` | INTEGER | FK → `instructors.id` (ON DELETE CASCADE), NOT NULL, INDEX | Instructor |
| `time_slot_id` | INTEGER | FK → `time_slots.id` (ON DELETE CASCADE), NOT NULL, INDEX | Target slot |
| `is_available` | BOOLEAN | NOT NULL, DEFAULT `TRUE` | Hard constraint availability flag |
| `is_preferred` | BOOLEAN | NOT NULL, DEFAULT `FALSE` | Soft optimization preference flag |
| — | — | UNIQUE(`instructor_id`, `time_slot_id`) | One rule per instructor-slot pair |

### 3.9 `timetable_versions`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Surrogate identifier |
| `name` | VARCHAR(120) | NOT NULL | Version name |
| `description` | TEXT | NULLABLE | Notes / generation summary |
| `status` | VARCHAR(30) | NOT NULL, INDEX | `draft`, `valid`, `invalid`, `approved`, `infeasible` |
| `strategy` | VARCHAR(40) | NOT NULL, DEFAULT `'balanced'` | Optimization strategy used |
| `solver_status` | VARCHAR(30) | NOT NULL, DEFAULT `'UNKNOWN'` | Raw OR-Tools status |
| `solve_time_ms` | FLOAT | NOT NULL, DEFAULT `0.0` | Solver runtime in milliseconds |
| `quality_score` | FLOAT | NOT NULL, DEFAULT `0.0` | Computed soft-constraint quality score (0–100) |
| `baseline_score` | FLOAT | NULLABLE | Unoptimized feasibility score for comparison |
| `conflict_count` | INTEGER | NOT NULL, DEFAULT `0` | Hard conflicts detected at last validation |
| `is_active` | BOOLEAN | NOT NULL, DEFAULT `FALSE`, INDEX | Currently active timetable version |
| `is_approved` | BOOLEAN | NOT NULL, DEFAULT `FALSE` | Approval flag (only `TRUE` when `conflict_count == 0`) |
| `created_at` | DATETIME | NOT NULL | Creation timestamp |
| `updated_at` | DATETIME | NOT NULL | Last modification timestamp |

### 3.10 `timetable_entries`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Surrogate identifier |
| `version_id` | INTEGER | FK → `timetable_versions.id` (ON DELETE CASCADE), NOT NULL, INDEX | Owning version |
| `course_id` | INTEGER | FK → `courses.id`, NOT NULL, INDEX | Scheduled course |
| `instructor_id` | INTEGER | FK → `instructors.id`, NOT NULL, INDEX | Assigned instructor |
| `classroom_id` | INTEGER | FK → `classrooms.id`, NOT NULL, INDEX | Assigned classroom |
| `section_id` | INTEGER | FK → `student_sections.id`, NOT NULL, INDEX | Assigned section |
| `session_number` | INTEGER | NOT NULL, DEFAULT `1` | Index of repeated weekly session |
| `day` | VARCHAR(20) | NOT NULL, INDEX | Working day name |
| `start_time` | VARCHAR(5) | NOT NULL | `HH:MM` start time |
| `end_time` | VARCHAR(5) | NOT NULL | `HH:MM` end time |
| `is_manual_override` | BOOLEAN | NOT NULL, DEFAULT `FALSE` | `TRUE` if edited manually or via AI confirm |
| `notes` | VARCHAR(255) | NULLABLE | Optional note / audit tag |
| — | — | INDEX(`version_id`, `day`, `start_time`) | Fast weekly & overlap lookup |

### 3.11 `application_settings`

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Surrogate identifier |
| `key` | VARCHAR(80) | UNIQUE, NOT NULL, INDEX | Setting key |
| `value` | TEXT | NOT NULL | JSON-serialized or plain setting value |
| `description` | VARCHAR(255) | NULLABLE | Human-readable purpose |
| `updated_at` | DATETIME | NOT NULL | Last update timestamp |

### 3.12 `activity_logs`

Lightweight audit log supporting the Dashboard "Recent Activities" feed and Observer pattern demonstration.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Surrogate identifier |
| `event_type` | VARCHAR(50) | NOT NULL, INDEX | e.g., `timetable_generated`, `entry_edited`, `ai_action_applied` |
| `message` | VARCHAR(300) | NOT NULL | Concise event summary |
| `severity` | VARCHAR(20) | NOT NULL, DEFAULT `'info'` | `info`, `success`, `warning`, `error` |
| `created_at` | DATETIME | NOT NULL, INDEX | Timestamp |

## 4. Key Indexing & Integrity Decisions

- Composite index `(version_id, day, start_time)` accelerates timetable grid loading and conflict checking.
- Foreign keys on `courses`, `instructor_availability`, and `timetable_entries` ensure referential integrity.
- Uniqueness constraints prevent duplicate `course_code`, `employee_code`, `room_number`, `section.code`, `(day, start_time, end_time)`, and `(instructor_id, time_slot_id)`.
- Service-layer and Pydantic validation protect against invalid time ranges (`start_time >= end_time`), negative counts/capacities, and deletion of referenced entities.
