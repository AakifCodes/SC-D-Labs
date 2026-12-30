"""Dashboard analytics service computing real KPIs and Recharts datasets."""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import WEEKDAY_ORDER
from app.models import (
    Classroom,
    Course,
    Instructor,
    StudentSection,
    TimeSlot,
    TimetableVersion,
)
from app.repositories import (
    ActivityRepository,
    ClassroomRepository,
    TimetableRepository,
)
from app.services.domain_mapper import build_scheduling_context, entry_orm_to_domain
from app.validators import build_default_validator


class DashboardService:
    """Computes live metrics for the Dashboard page."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_summary(self) -> dict[str, Any]:
        total_courses = self.db.scalar(select(func.count(Course.id))) or 0
        total_labs = self.db.scalar(select(func.count(Course.id)).where(Course.is_lab.is_(True))) or 0
        total_instructors = self.db.scalar(select(func.count(Instructor.id))) or 0
        total_classrooms = self.db.scalar(select(func.count(Classroom.id))) or 0
        total_lab_rooms = self.db.scalar(
            select(func.count(Classroom.id)).where(Classroom.room_type == "Laboratory")
        ) or 0
        total_sections = self.db.scalar(select(func.count(StudentSection.id))) or 0
        total_active_slots = self.db.scalar(
            select(func.count(TimeSlot.id)).where(TimeSlot.is_break.is_(False))
        ) or 0
        total_versions = self.db.scalar(select(func.count(TimetableVersion.id))) or 0

        tt_repo = TimetableRepository(self.db)
        active = tt_repo.get_active_version()
        active_info = None
        room_utilization = []
        day_distribution = []
        conflict_count = 0

        rooms = ClassroomRepository(self.db).list_ordered()
        if active:
            full = tt_repo.get_version_with_entries(active.id)
            if full:
                ctx = build_scheduling_context(self.db)
                report = build_default_validator().validate(
                    [entry_orm_to_domain(e) for e in full.entries], ctx
                )
                conflict_count = report.conflict_count
                active_info = {
                    "id": full.id,
                    "name": full.name,
                    "status": full.status,
                    "is_approved": full.is_approved,
                    "quality_score": round(full.quality_score, 1),
                    "baseline_score": round(full.baseline_score, 1) if full.baseline_score is not None else None,
                    "conflict_count": conflict_count,
                    "entry_count": len(full.entries),
                    "solver_status": full.solver_status,
                    "strategy": full.strategy,
                    "solve_time_ms": round(full.solve_time_ms, 1),
                }

                # Room utilization chart (% of active weekly slots used)
                room_used: dict[int, int] = defaultdict(int)
                day_counts: dict[str, int] = defaultdict(int)
                active_slots_by_day = ctx.active_slots
                for e in full.entries:
                    day_counts[e.day] += 1
                    covered = sum(
                        1 for s in active_slots_by_day
                        if s.overlaps_range(e.day, e.start_time, e.end_time)
                    )
                    room_used[e.classroom_id] += max(1, covered)

                denom = max(1, total_active_slots)
                for room in rooms:
                    used = room_used.get(room.id, 0)
                    room_utilization.append({
                        "room": room.room_number,
                        "type": room.room_type,
                        "capacity": room.capacity,
                        "slots_used": used,
                        "utilization_pct": round(min(100.0, (used / denom) * 100.0), 1),
                    })

                for day in sorted({s.day for s in active_slots_by_day}, key=lambda d: WEEKDAY_ORDER.get(d, 99)):
                    day_distribution.append({"day": day[:3], "sessions": day_counts.get(day, 0)})

        if not room_utilization:
            for room in rooms:
                room_utilization.append({
                    "room": room.room_number,
                    "type": room.room_type,
                    "capacity": room.capacity,
                    "slots_used": 0,
                    "utilization_pct": 0.0,
                })

        avg_util = (
            round(sum(r["utilization_pct"] for r in room_utilization) / len(room_utilization), 1)
            if room_utilization else 0.0
        )

        activities = [
            {
                "id": a.id,
                "event_type": a.event_type,
                "message": a.message,
                "severity": a.severity,
                "created_at": a.created_at,
            }
            for a in ActivityRepository(self.db).list_recent(limit=8)
        ]

        return {
            "totals": {
                "courses": total_courses,
                "lab_courses": total_labs,
                "instructors": total_instructors,
                "classrooms": total_classrooms,
                "lab_rooms": total_lab_rooms,
                "sections": total_sections,
                "active_slots": total_active_slots,
                "timetable_versions": total_versions,
                "conflicts": conflict_count,
                "avg_room_utilization_pct": avg_util,
            },
            "active_timetable": active_info,
            "room_utilization": room_utilization,
            "day_distribution": day_distribution,
            "recent_activities": activities,
        }
