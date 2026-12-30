"""Timetable quality scorer computing normalized 0-100 optimization metrics."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from app.core.constants import MAX_QUALITY_SCORE, MIN_QUALITY_SCORE
from app.domain.entities import SchedulingContext, TimetableEntryDomain


@dataclass
class QualityMetrics:
    quality_score: float
    section_gaps: int
    instructor_gaps: int
    preferred_slot_hits: int
    total_sessions: int
    preferred_rate_pct: float
    same_day_duplicates: int
    avg_room_utilization_pct: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "quality_score": round(self.quality_score, 2),
            "section_gaps": self.section_gaps,
            "instructor_gaps": self.instructor_gaps,
            "preferred_slot_hits": self.preferred_slot_hits,
            "total_sessions": self.total_sessions,
            "preferred_rate_pct": round(self.preferred_rate_pct, 1),
            "same_day_duplicates": self.same_day_duplicates,
            "avg_room_utilization_pct": round(self.avg_room_utilization_pct, 1),
        }


class QualityScorer:
    """Evaluates soft-constraint quality independently of the CP-SAT solver."""

    def score(
        self,
        entries: list[TimetableEntryDomain],
        context: SchedulingContext,
    ) -> QualityMetrics:
        if not entries:
            return QualityMetrics(0.0, 0, 0, 0, 0, 0.0, 0, 0.0)

        active_by_day: dict[str, list] = defaultdict(list)
        for slot in context.active_slots:
            active_by_day[slot.day].append(slot)
        for day in active_by_day:
            active_by_day[day].sort(key=lambda s: s.start_minutes)

        section_gaps = self._count_idle_gaps(entries, active_by_day, key="section_id")
        instructor_gaps = self._count_idle_gaps(entries, active_by_day, key="instructor_id")

        preferred_hits = 0
        same_day_course_counts: dict[tuple[int, str], int] = defaultdict(int)
        utilization_ratios: list[float] = []

        for entry in entries:
            same_day_course_counts[(entry.course_id, entry.day)] += 1

            instructor = context.instructors.get(entry.instructor_id)
            covered_slots = [
                s for s in active_by_day.get(entry.day, [])
                if s.overlaps_range(entry.day, entry.start_time, entry.end_time)
            ]
            if instructor and covered_slots and all(instructor.is_preferred_slot(s.id) for s in covered_slots):
                preferred_hits += 1

            room = context.classrooms.get(entry.classroom_id)
            section = context.sections.get(entry.section_id)
            if room and section and room.capacity > 0:
                utilization_ratios.append(min(1.0, section.student_count / room.capacity))

        same_day_duplicates = sum(max(0, cnt - 1) for cnt in same_day_course_counts.values())
        total = len(entries)
        pref_pct = (preferred_hits / total) * 100.0
        avg_util_pct = (sum(utilization_ratios) / len(utilization_ratios) * 100.0) if utilization_ratios else 0.0

        # Weighted 0-100 score combining all soft goals transparently
        base_score = 70.0
        base_score += 20.0 * (preferred_hits / total)
        base_score += 10.0 * (avg_util_pct / 100.0)
        base_score -= min(35.0, section_gaps * 4.0)
        base_score -= min(20.0, instructor_gaps * 2.5)
        base_score -= min(25.0, same_day_duplicates * 8.0)

        clamped = max(MIN_QUALITY_SCORE, min(MAX_QUALITY_SCORE, base_score))
        return QualityMetrics(
            quality_score=clamped,
            section_gaps=section_gaps,
            instructor_gaps=instructor_gaps,
            preferred_slot_hits=preferred_hits,
            total_sessions=total,
            preferred_rate_pct=pref_pct,
            same_day_duplicates=same_day_duplicates,
            avg_room_utilization_pct=avg_util_pct,
        )

    @staticmethod
    def _count_idle_gaps(
        entries: list[TimetableEntryDomain],
        active_by_day: dict[str, list],
        key: str,
    ) -> int:
        grouped: dict[tuple[int, str], set[int]] = defaultdict(set)
        for entry in entries:
            owner_id = getattr(entry, key)
            slots = active_by_day.get(entry.day, [])
            for idx, slot in enumerate(slots):
                if slot.overlaps_range(entry.day, entry.start_time, entry.end_time):
                    grouped[(owner_id, entry.day)].add(idx)

        gaps = 0
        for occupied in grouped.values():
            if len(occupied) < 2:
                continue
            low, high = min(occupied), max(occupied)
            gaps += sum(1 for i in range(low + 1, high) if i not in occupied)
        return gaps
