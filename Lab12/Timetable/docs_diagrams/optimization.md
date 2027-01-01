# Performance Optimization Report

All measurements below were collected by actually running `backend/benchmark.py` and `vite build` on this machine (Windows, Python 3.12.1, Node 21.4.0, OR-Tools 9.15.6755).

## 1. Techniques Applied

### Scheduling Engine (OR-Tools CP-SAT)
- **Pre-filtered candidate generation**: Variables `x[s, r, t]` are only instantiated for eligible classrooms (available, sufficient capacity, matching `required_room_type` / `Laboratory`) and instructor-available contiguous slot blocks. Invalid assignments are never added as solver variables.
- **Early-break interval pruning**: `ConstraintValidator` groups entries by `(day, resource_id)` and sorts by start time, breaking immediately once `e2.start_minutes >= e1.end_minutes`.
- **Linearized gap penalty**: Prefix (`before[i]`) and suffix (`after[i]`) boolean accumulators reduce gap-detection constraints from quadratic to linear in the number of daily slots.
- **Multi-worker search with bounded time limit**: `num_search_workers = 4` and configurable `max_time_in_seconds` (default `15s`).

### Database & Backend
- **SQLite WAL mode + Foreign Keys** (`PRAGMA journal_mode=WAL`, `PRAGMA foreign_keys=ON`).
- **Targeted indexes**: Composite index `(version_id, day, start_time)` on `timetable_entries` plus indexes on foreign keys and unique codes.
- **Eager loading (`selectinload` / `joinedload`)**: Eliminates N+1 queries when fetching courses, instructors with availability rules, and timetable versions with entries.

### Frontend
- **Route-level lazy loading (`React.lazy` + `Suspense`)** across all 12 pages.
- **Manual Rollup vendor chunking** (`react`, `charts`, `icons`) in `frontend/vite.config.js`.
- **Memoized grid filtering** (`useMemo`) in `TimetableViewer.jsx`.

## 2. Measured Benchmark Results (`backend/benchmark.py`)

- **Database schema creation + sample data seed**: `113.77 ms`
- **ConstraintValidator average runtime (50 runs, all 6 rules)**: **`0.682 ms`**

| Strategy | OR-Tools Status | Solve Time (ms) | Quality Score (/100) | Student Idle Gaps | Preferred Slot Rate |
|---|---:|---:|---:|---:|---:|
| `feasibility_only` *(baseline)* | OPTIMAL | 94.64 ms | **47.27** | 8 | 58.8% |
| `balanced` | OPTIMAL | 318.83 ms | **98.93** (+51.66) | 0 | 100.0% |
| `compact_students` | OPTIMAL | 329.13 ms | **98.93** (+51.66) | 0 | 100.0% |
| `preference_first` | OPTIMAL | 252.80 ms | **98.38** (+51.11) | 0 | 100.0% |

### API Response Times (TestClient against seeded SQLite)

| Endpoint | HTTP Status | Latency (ms) |
|---|---:|---:|
| `GET /api/health` | 200 | 43.79 ms *(includes cold start)* |
| `GET /api/dashboard` | 200 | 22.34 ms |
| `GET /api/courses` | 200 | 13.33 ms |
| `GET /api/instructors` | 200 | 17.91 ms |
| `GET /api/time-slots` | 200 | 12.84 ms |

## 3. Production Frontend Bundle (`vite build`)

- Total build time: `6.88s` (2,246 modules transformed).
- Route chunks are cleanly isolated between `1.49 kB` and `11.22 kB` (before gzip), with heavy libraries cached separately in `charts` (`385.83 kB` / `106.26 kB` gzip) and `react` (`163.90 kB` / `53.46 kB` gzip).

## 4. Remaining Optimization Opportunities
- Large university-scale datasets (100+ courses) can benefit from server-side pagination on entity tables and caching the `SchedulingContext` snapshot per version.
- The Recharts vendor bundle can be further reduced by importing only `BarChart` primitives if bundle size becomes critical.
