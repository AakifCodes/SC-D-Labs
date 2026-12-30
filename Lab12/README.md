# CSE-301 - Lab 12: Smart University Timetable Generator

**Course:** Software Construction and Development  
**University:** UIT University  
**Semester:** Fall 2026

This lab implements an editable, full-stack **Smart University Timetable Generator**. The application converts course, instructor, classroom, section, availability, and scheduling-slot data into a weekly timetable while detecting conflicts and preventing invalid approved schedules.

## Project

The complete implementation is located in [Timetable](./Timetable/):

- [Project README](./Timetable/README.md)
- [Backend setup and source](./Timetable/backend/)
- [Frontend application](./Timetable/frontend/)
- [Requirements and design documents](./Timetable/docs/)
- [Sample timetable data](./Timetable/data/sample_data.json)
- [Windows executable](./Timetable/SmartTimetable.exe)

## Implemented Features

- CRUD management for courses, instructors, and classrooms
- Configurable working days and time slots
- Automatic timetable generation with constraint-aware optimization
- Weekly timetable viewing and manual editing
- Conflict detection for instructors, rooms, student sections, capacity, availability, and laboratory rooms
- Partial overlap detection for longer class sessions
- Save, approve, restore, CSV export, and PDF export workflows
- Human-confirmed AI timetable assistant with an offline fallback mode
- Independent validation before manual edits or AI changes are accepted

## Scheduling Constraints

1. An instructor cannot have overlapping classes.
2. A classroom cannot be double-booked.
3. A student section cannot have overlapping classes.
4. Classes must respect instructor availability and break periods.
5. Room capacity must be sufficient for the section.
6. Laboratory courses must use suitable laboratory rooms.

Every proposed timetable or edit is checked independently before it is saved or approved.

## Technology Stack

- **Frontend:** React, Vite, Tailwind CSS
- **Backend:** Python, FastAPI, SQLAlchemy, Alembic
- **Database:** SQLite
- **Scheduling:** Google OR-Tools CP-SAT
- **AI:** OpenAI-compatible API, Gemini API, or documented offline fallback
- **Testing:** Python `unittest` and Vitest
- **Packaging:** PyInstaller

## Quick Start

The simplest Windows launch option is:

```bat
cd Timetable
scripts\setup.bat
scripts\run.bat
```

The application will open at `http://127.0.0.1:8000`.

For development commands, test instructions, executable build steps, and default demo accounts, see the [Timetable README](./Timetable/README.md).

## AI-Assisted Workflow

The AI assistant converts a natural-language request into a structured timetable proposal. It does not directly overwrite or approve the schedule:

1. The user enters a request.
2. The AI adapter proposes a structured change.
3. The application validates the proposal against all scheduling constraints.
4. The user reviews and confirms or rejects it.

If no API key is configured, the application clearly identifies its rule-based offline demo mode.

## Testing

```powershell
cd Timetable\backend
.\venv\Scripts\python.exe -m unittest discover -s tests -v

cd ..\frontend
npm test
```

## Documentation

The [docs folder](./Timetable/docs/) contains requirements analysis, UML and ER diagrams, application flowchart, use-case documentation, data design, scheduling optimization, AI evaluation, testing, refactoring, performance optimization, and requirements traceability.
