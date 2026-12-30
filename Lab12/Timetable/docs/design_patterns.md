# Design Patterns & SOLID Architecture

This document explains where object-oriented design patterns and SOLID principles are genuinely applied in the Smart University Timetable Generator backend (`backend/app/`).

## 1. Design Patterns Implemented

| Pattern | Location | Purpose & Rationale |
|---|---|---|
| **Strategy Pattern** | `backend/app/scheduler/base.py`, `strategies.py` | Encapsulates interchangeable soft-constraint optimization weight profiles (`BalancedStrategy`, `CompactStudentStrategy`, `PreferenceFirstStrategy`) without modifying the CP-SAT solver core. |
| **Factory Pattern** | `backend/app/scheduler/factory.py`, `backend/app/ai/factory.py` | Centralizes creation of scheduling strategies (`StrategyFactory`) and AI provider adapters (`AIProviderFactory`) from configuration strings, avoiding scattered `if/elif` chains across services and routes. |
| **Repository Pattern** | `backend/app/repositories/` | Isolates SQLAlchemy persistence queries behind focused repositories (`CourseRepository`, `InstructorRepository`, `ClassroomRepository`, `SectionRepository`, `TimeSlotRepository`, `TimetableRepository`, `SettingsRepository`, `ActivityRepository`). |
| **Adapter Pattern** | `backend/app/ai/base.py`, `openai_adapter.py`, `gemini_adapter.py`, `fallback_adapter.py` | Presents a uniform `AIProviderAdapter.interpret(prompt, context)` interface across OpenAI-compatible HTTP APIs, Google Gemini APIs, and the deterministic offline fallback parser. |
| **Composite / Rule Pattern** | `backend/app/validators/base.py`, `rules.py`, `validator.py` | `ConstraintValidator` composes independent `ValidationRule` implementations (C1–C6). New constraints can be added by registering a new rule subclass with zero changes to existing rules. |
| **Observer Pattern** | `backend/app/services/event_bus.py` | `EventBus` publishes domain events (`timetable_generated`, `entry_edited`, `timetable_approved`, `ai_action_applied`, `demo_loaded`) to subscribers such as `ActivityLogObserver`, keeping core scheduling/service code decoupled from dashboard audit logging. |
| **Dependency Injection** | `backend/app/api/deps.py` | FastAPI `Depends(...)` injects SQLAlchemy sessions and service instances into route handlers, simplifying testing with isolated in-memory/temp SQLite databases. |

## 2. SOLID Principles Applied

1. **Single Responsibility Principle (SRP)**
   - Domain dataclasses (`backend/app/domain/entities.py`) model scheduling data and overlap math.
   - `CPSATScheduler` solves optimization models.
   - `ConstraintValidator` checks conflicts independently.
   - `ExportService` formats CSV/PDF documents.
   - API routes only handle HTTP request/response serialization.
2. **Open/Closed Principle (OCP)**
   - Add a new scheduling optimization preference by subclassing `SchedulingStrategy` and registering it in `StrategyFactory`.
   - Add a new validation rule by subclassing `ValidationRule` and appending it to `ConstraintValidator`.
   - Add a new LLM provider by subclassing `AIProviderAdapter` and registering it in `AIProviderFactory`.
3. **Liskov Substitution Principle (LSP)**
   - Any `SchedulingStrategy`, `ValidationRule`, or `AIProviderAdapter` subclass can replace its base abstraction transparently without breaking callers.
4. **Interface Segregation Principle (ISP)**
   - Repositories expose narrow entity-specific methods instead of one monolithic DAO interface.
   - `AIProviderAdapter` has a single focused `interpret()` contract; `ValidationRule` has a single `validate()` method.
5. **Dependency Inversion Principle (DIP)**
   - `TimetableService` and `AITimetableAssistant` depend on abstract contracts (`SchedulingStrategy`, `ValidationRule`, `AIProviderAdapter`, `EventBus`) injected via constructors rather than hard-coding concrete providers or database globals.
