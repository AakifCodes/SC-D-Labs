"""Performance benchmark script recording REAL measured timings for docs/optimization.md."""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND_DIR))

from app.database.base import Base
from app.database.seed_data import load_sample_dataset
from app.database.session import _configure_sqlite_pragmas, get_db
from app.main import create_app
from app.scheduler import CPSATScheduler, StrategyFactory
from app.services.domain_mapper import build_scheduling_context
from app.validators import build_default_validator


def run_benchmark() -> None:
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    eng = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False}, future=True)
    event.listen(eng, "connect", _configure_sqlite_pragmas)
    t0 = time.perf_counter()
    Base.metadata.create_all(bind=eng)
    Session = sessionmaker(bind=eng, autoflush=False, autocommit=False, expire_on_commit=False)
    db = Session()
    load_sample_dataset(db, reset=True)
    init_ms = (time.perf_counter() - t0) * 1000.0

    ctx = build_scheduling_context(db)
    scheduler = CPSATScheduler(time_limit_seconds=15.0)
    validator = build_default_validator()

    print(f"DB init + seed time: {init_ms:.2f} ms")
    print("-" * 70)
    print(f"{'Strategy':<20} {'Status':<10} {'Time (ms)':>10} {'Score':>8} {'Gaps':>6} {'Pref%':>7}")
    print("-" * 70)

    baseline_score = None
    last_entries = []
    for name in ["feasibility_only", "balanced", "compact_students", "preference_first"]:
        strat = StrategyFactory.create(name)
        res = scheduler.generate(ctx, strategy=strat)
        qm = res.quality_metrics
        if name == "feasibility_only":
            baseline_score = qm.get("quality_score", 0.0)
        last_entries = res.entries
        print(
            f"{name:<20} {res.solver_status:<10} {res.solve_time_ms:>10.2f} "
            f"{qm.get('quality_score', 0):>8.2f} {qm.get('section_gaps', 0):>6} {qm.get('preferred_rate_pct', 0):>6.1f}%"
        )

    # Validation speed (average over 50 runs)
    t_val = time.perf_counter()
    for _ in range(50):
        validator.validate(last_entries, ctx)
    val_avg_ms = ((time.perf_counter() - t_val) * 1000.0) / 50.0
    print("-" * 70)
    print(f"ConstraintValidator avg time (50 runs, 6 rules): {val_avg_ms:.3f} ms")

    # API response time benchmark
    app = create_app()
    app.dependency_overrides[get_db] = lambda: (yield db)
    client = TestClient(app)
    for ep in ["/api/health", "/api/dashboard", "/api/courses", "/api/instructors", "/api/time-slots"]:
        ts = time.perf_counter()
        resp = client.get(ep)
        ms = (time.perf_counter() - ts) * 1000.0
        print(f"GET {ep:<20} -> HTTP {resp.status_code} ({ms:.2f} ms)")

    print(f"Baseline quality score: {baseline_score:.2f}/100")

    db.close()
    eng.dispose()
    try:
        os.remove(db_path)
    except OSError:
        pass


if __name__ == "__main__":
    run_benchmark()
