# Testing Documentation — LO4

## 1. Testing Strategy

- **Backend**: Python standard library `unittest` framework using `IsolatedDBTestCase` (`backend/tests/test_base.py`), which provisions a fresh temporary SQLite database seeded with `data/sample_data.json` for every test case (guaranteeing isolation and repeatability).
- **Frontend**: `vitest` + `@testing-library/react` + `@testing-library/jest-dom` (`frontend/src/test/App.test.jsx`).
- **External AI calls**: No tests rely on external LLM API keys or network calls; `FallbackRuleAdapter` is used deterministically.

## 2. Test Execution Commands

```powershell
# Backend unit & integration tests (unittest)
cd backend
.\venv\Scripts\python.exe -m unittest discover -s tests -v

# Frontend tests (Vitest)
cd frontend
npm test
```

## 3. Actual Executed Test Results

### Backend (`unittest` — 20/20 PASSED in 5.386s)

| Test Case | Module | Verifies | Result |
|---|---|---|---|
| `test_partial_time_interval_overlap_helper` | `test_validators.py` | 09:00–11:00 vs 10:00–11:00 overlap; back-to-back non-overlap | OK |
| `test_valid_schedule_passes_all_rules` | `test_validators.py` | Valid timetable passes all 6 rules | OK |
| `test_instructor_partial_overlap_detected` | `test_validators.py` | C1 Instructor conflict (partial overlap) | OK |
| `test_classroom_overlap_detected` | `test_validators.py` | C2 Classroom conflict (partial overlap) | OK |
| `test_student_section_overlap_detected` | `test_validators.py` | C3 Student section conflict (partial overlap) | OK |
| `test_instructor_availability_violation_detected` | `test_validators.py` | C4 Instructor unavailable slot | OK |
| `test_break_period_overlap_detected` | `test_validators.py` | Break-period overlap rejected | OK |
| `test_insufficient_classroom_capacity_detected` | `test_validators.py` | C5 Classroom capacity < section size | OK |
| `test_lab_requirement_violation_detected` | `test_validators.py` | C6 Lab course in Lecture Room rejected | OK |
| `test_valid_timetable_generation_with_sample_data` | `test_scheduler_and_services.py` | FR05 OR-Tools generation (17 sessions, 0 conflicts, labs in labs) | OK |
| `test_infeasible_schedule_detected` | `test_scheduler_and_services.py` | Infeasible scenario raises `InfeasibleScheduleError` with diagnostics | OK |
| `test_invalid_manual_edit_rejected` | `test_scheduler_and_services.py` | FR07 conflicting manual edit rejected | OK |
| `test_valid_manual_edit_accepted` | `test_scheduler_and_services.py` | FR07 valid manual edit persisted & flagged `is_manual_override` | OK |
| `test_invalid_timetable_cannot_be_approved` | `test_scheduler_and_services.py` | FR08/FR09 invalid timetable blocked from approval | OK |
| `test_valid_timetable_approval_and_exports` | `test_scheduler_and_services.py` | FR09 approval + CSV & PDF (`%PDF`) export generation | OK |
| `test_ai_assistant_fallback_honesty_and_validation` | `test_scheduler_and_services.py` | LO6 fallback label, validation, reject, and confirm workflow | OK |
| `test_all_strategies_produce_valid_schedules` | `test_scheduler_and_services.py` | All 3 optimization strategies generate 0-conflict schedules | OK |
| `test_health_and_dashboard` | `test_api.py` | `/api/health` and `/api/dashboard` minimum sample data counts | OK |
| `test_generate_approve_and_export_via_api` | `test_api.py` | End-to-end API generate → approve → CSV/PDF export | OK |
| `test_crud_classroom_and_ai_status` | `test_api.py` | Classroom CRUD + `/api/ai/status` fallback honesty | OK |

### Frontend (`Vitest` — 2/2 PASSED in 3.54s)

| Test | File | Result |
|---|---|---|
| `renders PageHeader and StatCard correctly` | `src/test/App.test.jsx` | PASS |
| `displays explicit Offline Demo / Fallback Mode banner when no LLM key is configured` | `src/test/App.test.jsx` | PASS |

## 4. Known Testing Limitations

- End-to-end Playwright/Cypress browser tests were not executed in this environment.
- Live OpenAI/Gemini network adapters are not exercised in CI/offline tests to avoid secret dependencies.
- Windows `.exe` runtime launch testing should be re-verified on a clean target Windows PC after PyInstaller build completes.
