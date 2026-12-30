# Smart University Timetable Generator

A full-stack, constraint-aware **Smart University Timetable Generator** built with **React + Vite + Tailwind CSS**, **FastAPI + SQLAlchemy + Alembic**, **SQLite**, **Google OR-Tools CP-SAT**, and a human-in-the-loop **AI Timetable Assistant**.

## 1. Overview & Problem Statement

Manual university timetable scheduling frequently introduces instructor double-bookings, classroom clashes, student-section overlaps, capacity mismatches, and laboratory misassignments. This application automates weekly scheduling using constraint programming, independently validates every generated or manually edited schedule against all six mandatory hard constraints (including partial time-interval overlaps), optimizes timetable quality, exports CSV/PDF reports, and provides an optional AI-assisted workflow with a clearly labeled offline fallback mode.

## 2. Technology Stack

- **Frontend**: React 18, Vite 5, Tailwind CSS 3, React Router 6, Axios, Lucide React, Recharts
- **Backend**: Python 3.12, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.0, Alembic
- **Database**: SQLite (`smart_timetable.db`, persisted in `%LOCALAPPDATA%\SmartTimetable\` when packaged as `.exe`)
- **Scheduling Engine**: Google OR-Tools CP-SAT Solver
- **Exports**: Python `csv` + ReportLab (landscape PDF)
- **AI Integration**: Configurable Adapter Pattern supporting OpenAI-compatible APIs, Google Gemini API, and an explicit offline rule-based Fallback/Demo mode
- **Testing**: Python `unittest` (backend) + Vitest / React Testing Library (frontend)
- **Packaging**: PyInstaller (Windows `.exe`)

## 3. Core Features (FR01–FR09)

1. **Courses Management (FR01)** — CRUD, search, lab toggle, weekly sessions, session duration (60/90/120/180 min).
2. **Instructor Management (FR02)** — CRUD, assigned courses, interactive availability & preference matrix.
3. **Classroom Management (FR03)** — Lecture Rooms and Laboratories, capacity, availability toggle.
4. **Scheduling Configuration (FR04)** — Configurable working days, slot durations, break periods, and custom individual slots (no hardcoded schedule).
5. **Automatic Timetable Generation (FR05)** — OR-Tools CP-SAT with hard constraints C1–C6, 3 soft optimization strategies (`balanced`, `compact_students`, `preference_first`), baseline comparison, and infeasibility diagnostics.
6. **Weekly Timetable Viewer (FR06)** — Filterable calendar grid by All Classes, Section, Instructor, or Classroom.
7. **Validated Manual Editing (FR07)** — Click any class card to modify day/time/room/instructor; conflicting edits are rejected with detailed explanations.
8. **Independent Conflict Validation (FR08)** — Dedicated `ConstraintValidator` checking C1–C6 and partial time overlaps (`s1 < t2 AND s2 < t1`); blocks approval of invalid timetables.
9. **Save, Approve, History & Export (FR09)** — Versioned persistence, activate/restore versions, approval gate, CSV and PDF downloads.
10. **AI Timetable Assistant (LO6)** — Natural language requests → structured proposal → independent validation → user confirmation/rejection, with honest Demo/Fallback mode badge when no API key is configured.

## 4. Mandatory Scheduling Constraints (C1–C6)

- **C1**: No instructor time-interval overlap
- **C2**: No classroom time-interval overlap
- **C3**: No student section time-interval overlap
- **C4**: Instructor availability & break-period respect
- **C5**: Classroom capacity ≥ student section size
- **C6**: Laboratory courses assigned only to available Laboratory rooms

## 5. Project Structure

```text
Timetable/
├── frontend/               # React + Vite + Tailwind UI & Vitest tests
├── backend/                # FastAPI, SQLAlchemy, Alembic, OR-Tools, Validators, AI, Tests
│   ├── app/
│   │   ├── api/            # REST endpoints
│   │   ├── ai/             # Adapter + Factory + Assistant service
│   │   ├── core/           # Config, constants, exceptions, logging
│   │   ├── database/       # Engine, session, init_db, seed_data
│   │   ├── domain/         # Pure OOP domain entities & overlap logic
│   │   ├── models/         # SQLAlchemy ORM models (10 tables)
│   │   ├── repositories/   # Repository pattern data access
│   │   ├── scheduler/      # OR-Tools CP-SAT, Strategy + Factory, QualityScorer
│   │   ├── schemas/        # Pydantic v2 validation schemas
│   │   ├── services/       # TimetableService, ExportService, DashboardService, EventBus
│   │   ├── validators/     # Independent 6-rule ConstraintValidator
│   │   └── main.py         # FastAPI app serving API + built React SPA
│   ├── alembic/            # Schema migrations (0001_initial_schema.py)
│   ├── tests/              # Python unittest suite (20 tests)
│   ├── benchmark.py        # Measured performance benchmarks
│   ├── run_server.py       # Single-process launcher / PyInstaller entry point
│   └── smart_timetable.spec
├── data/sample_data.json   # Preloaded academic dataset (10 courses, 5 instructors, 5 rooms, 3 sections)
├── docs/                   # All 5 mandatory UML/ER/Flowchart artifacts + reports
├── scripts/                # Windows setup.bat, run.bat, build_frontend.bat, build_exe.bat
├── .env.example
├── .gitignore
└── LICENSE
```

## 6. Quick Start (Windows)

### Option A: One-command launch (served through FastAPI)

```bat
scripts\setup.bat
scripts\run.bat
```

The server starts at `http://127.0.0.1:8000` and opens your default browser automatically.

### Option B: Development mode (hot reload)

```powershell
# Terminal 1 — Backend
cd backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm run dev
```

### AI API Configuration (Optional)

Copy `.env.example` to `.env` and set `AI_PROVIDER=openai` (with `OPENAI_API_KEY`) or `AI_PROVIDER=gemini` (with `GEMINI_API_KEY`). Without a key, the app remains 100% usable in clearly labeled **Offline Demo / Fallback Mode**.

## 7. Running Tests & Benchmarks

```powershell
# Backend unittest suite (20/20 passed)
cd backend
.\venv\Scripts\python.exe -m unittest discover -s tests -v

# Performance benchmark
.\venv\Scripts\python.exe benchmark.py

# Frontend Vitest suite (2/2 passed)
cd frontend
npm test
```

## 8. Building the Windows Executable (PyInstaller)

```bat
scripts\build_exe.bat
```

Output is placed in `backend\dist\SmartTimetable\SmartTimetable.exe`. Double-clicking the executable starts the bundled FastAPI + React app and opens your browser. Persistent SQLite data is stored under `%LOCALAPPDATA%\SmartTimetable\smart_timetable.db`.

## 9. Sample Data & Demo Scenarios

On first startup, `data/sample_data.json` is automatically seeded with:
- **10 courses** (including **3 lab courses** lasting 120 minutes)
- **5 instructors** (with configured unavailable & preferred slots)
- **5 classrooms** (3 Lecture Rooms including small `R-201` capacity 35, and 2 Laboratories `LAB-1`, `LAB-2`)
- **3 student sections** (`SE-4A` 42, `SE-4B` 38, `CS-2A` 55)
- **5 working days** × 6 teaching slots + 1 lunch break per day

Use **Conflict Reports → Load Demo Conflicts** to inspect intentional C1–C6 conflicts (including partial time overlaps), and **Settings → Reset Sample Data** to restore the original dataset anytime.

## 10. Documentation Index

- [Requirements Analysis](file:///c:/Users/24sp-028-se/Desktop/Timetable/docs/requirements_analysis.md)
- [Data Design & ERD](file:///c:/Users/24sp-028-se/Desktop/Timetable/docs/data_design.md)
- [Design Patterns & SOLID](file:///c:/Users/24sp-028-se/Desktop/Timetable/docs/design_patterns.md)
- [Scheduling Optimization](file:///c:/Users/24sp-028-se/Desktop/Timetable/docs/scheduling_optimization.md)
- [AI Feature & Critical Evaluation](file:///c:/Users/24sp-028-se/Desktop/Timetable/docs/ai_feature.md)
- [Testing Report](file:///c:/Users/24sp-028-se/Desktop/Timetable/docs/testing.md)
- [Refactoring Log](file:///c:/Users/24sp-028-se/Desktop/Timetable/docs/refactoring.md)
- [Performance Optimization](file:///c:/Users/24sp-028-se/Desktop/Timetable/docs/optimization.md)
- [Requirements Traceability Matrix](file:///c:/Users/24sp-028-se/Desktop/Timetable/docs/requirements_traceability.md)

## 11. Git Initialization Note

`git` was not installed in the build environment. After installing Git, initialize and commit the repository using:

```powershell
git init
git add .
git commit -m "Initial commit: complete Smart University Timetable Generator"
```

## 12. Known Limitations

- Single-administrator desktop design (no authentication/RBAC).
- Assumes a fixed weekly schedule without date-specific holidays.
- Offline AI fallback uses deterministic rule-based parsing rather than semantic LLM reasoning.
- PyInstaller `.exe` packaging scripts and spec are provided; rebuild/verify on target Windows machines when redistributing.
