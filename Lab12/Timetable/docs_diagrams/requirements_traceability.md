# Requirements Traceability Matrix

Maps every Learning Outcome (LO1–LO6), Functional Requirement (FR01–FR10), Scheduling Constraint (C1–C6), Design Artifact, and Testing Requirement to its implementation.

## 1. Learning Outcomes (LO1–LO6)

| ID | Description | Implementation / Evidence | Verification / Status |
|---|---|---|---|
| **LO1** | Analyze a real-world problem | [requirements_analysis.md](requirements_analysis.md), [data_design.md](data_design.md), four authentication-aware UML/ER/flowchart diagrams | Completed |
| **LO2** | Design a modular Python application | Pure domain layer (`domain/entities.py`), repositories, services, scheduler, validators, AI adapters; [design_patterns.md](design_patterns.md) | Completed |
| **LO3** | Implement timetable generation & conflict validation | `CPSATScheduler` (`scheduler/cp_sat_scheduler.py`), `ConstraintValidator` (`validators/rules.py`), manual edit checks | Completed & tested (20/20 unittest) |
| **LO4** | Test application behavior | Python tests (`backend/tests/`), Vitest (`frontend/src/test/`), [testing.md](testing.md), including viewer/admin access-control tests | Implemented and validated for this change |
| **LO5** | Use Git/GitHub | `.gitignore`, `README.md`, existing GitHub repository and organized project structure | Tracked in `AakifCodes/SC-D-Labs` |
| **LO6** | Integrate and critically evaluate an AI-assisted feature | `AITimetableAssistant`, OpenAI/Gemini/Fallback adapters, `AIAssistant.jsx`, [ai_feature.md](ai_feature.md) | Completed & tested |

## 2. Functional Requirements (FR01–FR10)

| ID | Title | Frontend | Backend | DB Table(s) | Related Tests | Status |
|---|---|---|---|---|---|---|
| **FR01** | Manage Courses | `Courses.jsx` | `/api/courses`, `CourseRepository` | `courses` | `test_health_and_dashboard` | Completed |
| **FR02** | Manage Instructors | `Instructors.jsx` (incl. availability matrix) | `/api/instructors`, `InstructorRepository` | `instructors`, `instructor_availability` | `test_instructor_availability_violation_detected` | Completed |
| **FR03** | Manage Classrooms | `Classrooms.jsx` | `/api/classrooms`, `ClassroomRepository` | `classrooms` | `test_crud_classroom_and_ai_status` | Completed |
| **FR04** | Define Scheduling Slots | `SchedulingConfig.jsx` | `/api/time-slots`, `/configure` | `time_slots` | `test_break_period_overlap_detected` | Completed |
| **FR05** | Generate Timetable | `GenerateTimetable.jsx` | `/api/timetable/generate`, `CPSATScheduler` | `timetable_versions`, `timetable_entries` | `test_valid_timetable_generation_with_sample_data`, `test_infeasible_schedule_detected` | Completed |
| **FR06** | View Timetable | `TimetableViewer.jsx` (week/section/instructor/room) | `/api/timetable/active`, `/versions/{id}` | `timetable_entries` | `test_generate_approve_and_export_via_api` | Completed |
| **FR07** | Edit Timetable | `TimetableViewer.jsx` edit modal | `PUT /versions/{id}/entries/{entry_id}` | `timetable_entries` | `test_invalid_manual_edit_rejected`, `test_valid_manual_edit_accepted` | Completed |
| **FR08** | Validate Timetable | `ConflictReports.jsx` | `ConstraintValidator`, `/validate` | `timetable_versions` | `test_validators.py` (9 tests), `test_invalid_timetable_cannot_be_approved` | Completed |
| **FR09** | Save & Export | `ExportHistory.jsx` | `/export/csv`, `/export/pdf`, `ExportService` | `timetable_versions`, `timetable_entries` | `test_valid_timetable_approval_and_exports` | Completed |
| **FR10** | Authentication and Roles | `AuthPage.jsx`, `AuthContext.jsx`, viewer-aware navigation | `/api/auth/*`, `get_current_user`, admin-only business API writes and viewer-safe reads | `users`, `auth_sessions` | `test_auth.py` | Implemented and covered by authentication, viewer/admin access-control, and sign-out tests |

## 3. Scheduling Constraints (C1–C6)

| # | Constraint | Scheduler Enforcement | Validator Rule | Test Case | Status |
|---|---|---|---|---|---|
| **C1** | Instructor Conflict | `ins_slot_vars` `AddAtMostOne` | `InstructorConflictRule` | `test_instructor_partial_overlap_detected` | Completed |
| **C2** | Classroom Conflict | `room_slot_vars` `AddAtMostOne` | `ClassroomConflictRule` | `test_classroom_overlap_detected` | Completed |
| **C3** | Student Section Conflict | `sec_slot_vars` `AddAtMostOne` | `SectionConflictRule` | `test_student_section_overlap_detected` | Completed |
| **C4** | Instructor Availability | Candidate block filtering | `InstructorAvailabilityRule` | `test_instructor_availability_violation_detected`, `test_break_period_overlap_detected` | Completed |
| **C5** | Classroom Capacity | `ClassroomDomain.can_host()` | `ClassroomCapacityRule` | `test_insufficient_classroom_capacity_detected` | Completed |
| **C6** | Laboratory Requirement | `ClassroomDomain.can_host()` | `LabRequirementRule` | `test_lab_requirement_violation_detected` | Completed |

## 4. Mandatory Design Artifacts

| Artifact | Path | Editable Source | Status |
|---|---|---|---|
| Requirements Analysis | `docs/requirements_analysis.md` | Markdown | Completed |
| Use Case Diagram | `docs/use_case_diagram.png` | `docs/use_case_diagram.puml` | Completed |
| Class Diagram | `docs/class_diagram.png` | `docs/class_diagram.puml` | Completed |
| Data Design & ERD | `docs/data_design.md`, `docs/er_diagram.png` | `docs/er_diagram.puml` | Completed |
| Application Flowchart | `docs/application_flowchart.png` | `docs/application_flowchart.puml` | Completed |
| Design Patterns | `docs/design_patterns.md` | Markdown | Completed |
| Scheduling Optimization | `docs/scheduling_optimization.md` | Markdown | Completed |
| AI Feature & Evaluation | `docs/ai_feature.md` | Markdown | Completed |
| Testing | `docs/testing.md` | Markdown | Completed |
| Refactoring | `docs/refactoring.md` | Markdown | Completed |
| Performance Optimization | `docs/optimization.md` | Markdown | Completed |
