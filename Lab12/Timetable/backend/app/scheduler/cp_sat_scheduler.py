"""Google OR-Tools CP-SAT constraint-based timetable scheduler."""
from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import dataclass

from ortools.sat.python import cp_model

from app.core.constants import (
    DEFAULT_SOLVER_TIME_LIMIT_SECONDS,
    ROOM_TYPE_LAB,
    WEEKDAY_ORDER,
)
from app.domain.entities import (
    ClassroomDomain,
    CourseDomain,
    SchedulingContext,
    TimeSlotDomain,
    TimetableEntryDomain,
)
from app.scheduler.base import ScheduleResult, SchedulingStrategy
from app.scheduler.optimizer import QualityScorer
from app.scheduler.strategies import BalancedStrategy, FeasibilityOnlyStrategy


@dataclass(frozen=True)
class _SessionSpec:
    index: int
    course: CourseDomain
    session_number: int


@dataclass(frozen=True)
class _SlotBlock:
    day: str
    start_time: str
    end_time: str
    slot_indices: tuple[int, ...]  # indices inside sorted active slots for that day
    slot_ids: tuple[int, ...]


@dataclass(frozen=True)
class _Candidate:
    var_index: int
    session: _SessionSpec
    room: ClassroomDomain
    block: _SlotBlock
    all_preferred: bool
    room_fit_score: int


class CPSATScheduler:
    """Constraint-based weekly timetable generator powered by OR-Tools CP-SAT."""

    def __init__(self, time_limit_seconds: float = DEFAULT_SOLVER_TIME_LIMIT_SECONDS) -> None:
        self.time_limit_seconds = time_limit_seconds
        self._scorer = QualityScorer()

    def generate(
        self,
        context: SchedulingContext,
        strategy: SchedulingStrategy | None = None,
        compute_baseline: bool = False,
        time_limit_seconds: float | None = None,
    ) -> ScheduleResult:
        active_strategy = strategy or BalancedStrategy()
        limit = time_limit_seconds if time_limit_seconds is not None else self.time_limit_seconds
        start = time.perf_counter()

        sessions = self._expand_sessions(context)
        if not sessions:
            return ScheduleResult(
                feasible=False,
                solver_status="NO_COURSES",
                solve_time_ms=0.0,
                diagnostics=["No courses are configured. Add at least one course before generating a timetable."],
                strategy_name=active_strategy.name,
                strategy_description=active_strategy.describe(),
            )

        active_by_day = self._group_active_slots_by_day(context.active_slots)
        if not active_by_day:
            return ScheduleResult(
                feasible=False,
                solver_status="NO_SLOTS",
                solve_time_ms=0.0,
                diagnostics=["No schedulable (non-break) time slots are configured."],
                strategy_name=active_strategy.name,
                strategy_description=active_strategy.describe(),
            )

        diagnostics = self._diagnose_pre_solve(sessions, context, active_by_day)
        if diagnostics:
            elapsed = (time.perf_counter() - start) * 1000.0
            return ScheduleResult(
                feasible=False,
                solver_status="INFEASIBLE",
                solve_time_ms=round(elapsed, 2),
                diagnostics=diagnostics,
                strategy_name=active_strategy.name,
                strategy_description=active_strategy.describe(),
            )

        # Optional baseline feasibility solve (no soft objective) to measure optimization gain
        baseline_score: float | None = None
        if compute_baseline and active_strategy.name != FeasibilityOnlyStrategy.name:
            base_res = self._solve(
                sessions, context, active_by_day, FeasibilityOnlyStrategy(), min(limit, 5.0)
            )
            if base_res.feasible:
                baseline_score = base_res.quality_metrics.get("quality_score")

        result = self._solve(sessions, context, active_by_day, active_strategy, limit)
        result.solve_time_ms = round((time.perf_counter() - start) * 1000.0, 2)
        result.baseline_quality_score = baseline_score
        return result

    def _solve(
        self,
        sessions: list[_SessionSpec],
        context: SchedulingContext,
        active_by_day: dict[str, list[TimeSlotDomain]],
        strategy: SchedulingStrategy,
        time_limit: float,
    ) -> ScheduleResult:
        t0 = time.perf_counter()
        blocks_by_duration: dict[int, list[_SlotBlock]] = {}
        candidates_by_session: dict[int, list[_Candidate]] = defaultdict(list)
        all_candidates: list[_Candidate] = []
        pre_diagnostics: list[str] = []

        for sess in sessions:
            course = sess.course
            section = context.sections.get(course.section_id)
            instructor = context.instructors.get(course.instructor_id)
            if not section or not instructor:
                pre_diagnostics.append(f"Course {course.course_code} references a missing instructor or section.")
                continue

            if course.session_duration_minutes not in blocks_by_duration:
                blocks_by_duration[course.session_duration_minutes] = self._build_contiguous_blocks(
                    active_by_day, course.session_duration_minutes
                )
            blocks = blocks_by_duration[course.session_duration_minutes]

            eligible_rooms = [
                r for r in context.classrooms.values()
                if r.can_host(section, course.required_room_type, course.is_lab)
            ]
            if not eligible_rooms:
                req = ROOM_TYPE_LAB if course.is_lab else course.required_room_type
                pre_diagnostics.append(
                    f"No available '{req}' room has capacity ≥ {section.student_count} for {course.course_code} (section {section.code})."
                )
                continue

            valid_blocks = [
                b for b in blocks
                if all(instructor.is_available_for_slot(sid) for sid in b.slot_ids)
            ]
            if not valid_blocks:
                pre_diagnostics.append(
                    f"Instructor {instructor.name} has no available contiguous {course.session_duration_minutes}-minute slot for {course.course_code}."
                )
                continue

            for block in valid_blocks:
                all_pref = all(instructor.is_preferred_slot(sid) for sid in block.slot_ids)
                for room in eligible_rooms:
                    fit = int(round((section.student_count / room.capacity) * 10))
                    cand = _Candidate(
                        var_index=len(all_candidates),
                        session=sess,
                        room=room,
                        block=block,
                        all_preferred=all_pref,
                        room_fit_score=fit,
                    )
                    all_candidates.append(cand)
                    candidates_by_session[sess.index].append(cand)

        if pre_diagnostics:
            return ScheduleResult(
                feasible=False,
                solver_status="INFEASIBLE",
                solve_time_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                diagnostics=pre_diagnostics,
                strategy_name=strategy.name,
                strategy_description=strategy.describe(),
            )

        model = cp_model.CpModel()
        x = [model.NewBoolVar(f"x_{c.var_index}") for c in all_candidates]

        # Hard Constraint 0: Every required session must be scheduled exactly once
        for sess in sessions:
            model.AddExactlyOne(x[c.var_index] for c in candidates_by_session[sess.index])

        # Group candidate vars by (resource, day, atomic_slot_index) for C1, C2, C3
        ins_slot_vars: dict[tuple[int, str, int], list] = defaultdict(list)
        room_slot_vars: dict[tuple[int, str, int], list] = defaultdict(list)
        sec_slot_vars: dict[tuple[int, str, int], list] = defaultdict(list)
        course_day_vars: dict[tuple[int, str], list] = defaultdict(list)

        for cand in all_candidates:
            v = x[cand.var_index]
            c = cand.session.course
            course_day_vars[(c.id, cand.block.day)].append(v)
            for s_idx in cand.block.slot_indices:
                ins_slot_vars[(c.instructor_id, cand.block.day, s_idx)].append(v)
                room_slot_vars[(cand.room.id, cand.block.day, s_idx)].append(v)
                sec_slot_vars[(c.section_id, cand.block.day, s_idx)].append(v)

        # Hard Constraint 1: No instructor overlap
        for bucket in ins_slot_vars.values():
            if len(bucket) > 1:
                model.AddAtMostOne(bucket)

        # Hard Constraint 2: No classroom overlap
        for bucket in room_slot_vars.values():
            if len(bucket) > 1:
                model.AddAtMostOne(bucket)

        # Hard Constraint 3: No student section overlap
        for bucket in sec_slot_vars.values():
            if len(bucket) > 1:
                model.AddAtMostOne(bucket)

        # Soft Optimization Objective (only if strategy has non-zero weights)
        weights = strategy.get_weights()
        terms = []

        if weights.preferred_slot_bonus > 0:
            for cand in all_candidates:
                if cand.all_preferred:
                    terms.append(weights.preferred_slot_bonus * x[cand.var_index])

        if weights.room_fit_bonus > 0:
            for cand in all_candidates:
                coef = (weights.room_fit_bonus * cand.room_fit_score) // 10
                if coef > 0:
                    terms.append(coef * x[cand.var_index])

        if weights.same_day_spread_penalty > 0:
            for (course_id, day), bucket in course_day_vars.items():
                if len(bucket) > 1:
                    extra = model.NewIntVar(0, len(bucket), f"dup_{course_id}_{day}")
                    model.Add(extra >= sum(bucket) - 1)
                    terms.append(-weights.same_day_spread_penalty * extra)

        if weights.section_gap_penalty > 0:
            terms.extend(
                self._build_gap_penalty_terms(
                    model, sec_slot_vars, active_by_day, weights.section_gap_penalty, "sec"
                )
            )

        if weights.instructor_gap_penalty > 0:
            terms.extend(
                self._build_gap_penalty_terms(
                    model, ins_slot_vars, active_by_day, weights.instructor_gap_penalty, "ins"
                )
            )

        if terms:
            model.Maximize(sum(terms))

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = max(1.0, float(time_limit))
        solver.parameters.num_search_workers = 4

        status = solver.Solve(model)
        status_name = solver.StatusName(status)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return ScheduleResult(
                feasible=False,
                solver_status=status_name,
                solve_time_ms=round(elapsed_ms, 2),
                diagnostics=self._build_post_infeasibility_hints(sessions, context, active_by_day),
                strategy_name=strategy.name,
                strategy_description=strategy.describe(),
            )

        entries: list[TimetableEntryDomain] = []
        for cand in all_candidates:
            if solver.Value(x[cand.var_index]) == 1:
                course = cand.session.course
                entries.append(
                    TimetableEntryDomain(
                        course_id=course.id,
                        instructor_id=course.instructor_id,
                        classroom_id=cand.room.id,
                        section_id=course.section_id,
                        session_number=cand.session.session_number,
                        day=cand.block.day,
                        start_time=cand.block.start_time,
                        end_time=cand.block.end_time,
                    )
                )

        # Deterministic sorting by day order, start time, section
        entries.sort(key=lambda e: (WEEKDAY_ORDER.get(e.day, 99), e.start_minutes, e.section_id, e.course_id))
        metrics = self._scorer.score(entries, context)

        return ScheduleResult(
            feasible=True,
            solver_status=status_name,
            solve_time_ms=round(elapsed_ms, 2),
            entries=entries,
            objective_value=float(solver.ObjectiveValue()) if terms else 0.0,
            strategy_name=strategy.name,
            strategy_description=strategy.describe(),
            quality_metrics=metrics.to_dict(),
        )

    @staticmethod
    def _build_gap_penalty_terms(
        model: cp_model.CpModel,
        slot_vars: dict[tuple[int, str, int], list],
        active_by_day: dict[str, list[TimeSlotDomain]],
        penalty_weight: int,
        prefix: str,
    ) -> list:
        """Linearized idle-gap penalty for an owner (section/instructor) per day.

        A slot `i` is an idle gap if `occupied[i] == 0` while at least one class
        exists before `i` (`has_before[i] == 1`) AND after `i` (`has_after[i] == 1`).
        """
        terms = []
        owners_by_day: dict[tuple[int, str], dict[int, list]] = defaultdict(dict)
        for (owner_id, day, s_idx), bucket in slot_vars.items():
            owners_by_day[(owner_id, day)][s_idx] = bucket

        for (owner_id, day), idx_map in owners_by_day.items():
            if len(idx_map) < 2:
                continue
            num_slots = len(active_by_day.get(day, []))
            if num_slots < 3:
                continue
            occ = []
            for i in range(num_slots):
                bucket = idx_map.get(i)
                if bucket:
                    b = model.NewBoolVar(f"{prefix}_occ_{owner_id}_{day}_{i}")
                    model.Add(b == sum(bucket))
                    occ.append(b)
                else:
                    occ.append(None)

            # Prefix: any class strictly before i
            before = [None] * num_slots
            running = None
            for i in range(1, num_slots):
                prev = occ[i - 1]
                if prev is not None and running is None:
                    running = prev
                elif prev is not None and running is not None:
                    nb = model.NewBoolVar(f"{prefix}_bef_{owner_id}_{day}_{i}")
                    model.AddMaxEquality(nb, [running, prev])
                    running = nb
                before[i] = running

            # Suffix: any class strictly after i
            after = [None] * num_slots
            running = None
            for i in range(num_slots - 2, -1, -1):
                nxt = occ[i + 1]
                if nxt is not None and running is None:
                    running = nxt
                elif nxt is not None and running is not None:
                    nb = model.NewBoolVar(f"{prefix}_aft_{owner_id}_{day}_{i}")
                    model.AddMaxEquality(nb, [running, nxt])
                    running = nb
                after[i] = running

            for i in range(1, num_slots - 1):
                if before[i] is None or after[i] is None:
                    continue
                gap = model.NewBoolVar(f"{prefix}_gap_{owner_id}_{day}_{i}")
                if occ[i] is None:
                    model.Add(gap >= before[i] + after[i] - 1)
                else:
                    model.Add(gap >= before[i] + after[i] - occ[i] - 1)
                terms.append(-penalty_weight * gap)
        return terms

    @staticmethod
    def _expand_sessions(context: SchedulingContext) -> list[_SessionSpec]:
        sessions: list[_SessionSpec] = []
        idx = 0
        for course in sorted(context.courses.values(), key=lambda c: c.id):
            for num in range(1, course.weekly_sessions + 1):
                sessions.append(_SessionSpec(index=idx, course=course, session_number=num))
                idx += 1
        return sessions

    @staticmethod
    def _group_active_slots_by_day(active_slots: list[TimeSlotDomain]) -> dict[str, list[TimeSlotDomain]]:
        grouped: dict[str, list[TimeSlotDomain]] = defaultdict(list)
        for slot in active_slots:
            grouped[slot.day].append(slot)
        ordered: dict[str, list[TimeSlotDomain]] = {}
        for day in sorted(grouped.keys(), key=lambda d: WEEKDAY_ORDER.get(d, 99)):
            ordered[day] = sorted(grouped[day], key=lambda s: (s.start_minutes, s.end_minutes))
        return ordered

    @staticmethod
    def _build_contiguous_blocks(
        active_by_day: dict[str, list[TimeSlotDomain]],
        duration_minutes: int,
    ) -> list[_SlotBlock]:
        """Build valid contiguous non-break slot blocks matching duration_minutes.

        A multi-slot block never spans across a lunch break or gap between slots.
        """
        blocks: list[_SlotBlock] = []
        for day, slots in active_by_day.items():
            n = len(slots)
            for i in range(n):
                total = slots[i].duration_minutes
                if total == duration_minutes:
                    blocks.append(
                        _SlotBlock(
                            day=day,
                            start_time=slots[i].start_time,
                            end_time=slots[i].end_time,
                            slot_indices=(i,),
                            slot_ids=(slots[i].id,),
                        )
                    )
                    continue
                if total > duration_minutes:
                    continue
                j = i
                indices = [i]
                ids = [slots[i].id]
                while j + 1 < n and total < duration_minutes:
                    # Must be contiguous (no break or time gap in between)
                    if slots[j].end_minutes != slots[j + 1].start_minutes:
                        break
                    j += 1
                    total += slots[j].duration_minutes
                    indices.append(j)
                    ids.append(slots[j].id)
                if total == duration_minutes:
                    blocks.append(
                        _SlotBlock(
                            day=day,
                            start_time=slots[i].start_time,
                            end_time=slots[j].end_time,
                            slot_indices=tuple(indices),
                            slot_ids=tuple(ids),
                        )
                    )
        return blocks

    @staticmethod
    def _diagnose_pre_solve(
        sessions: list[_SessionSpec],
        context: SchedulingContext,
        active_by_day: dict[str, list[TimeSlotDomain]],
    ) -> list[str]:
        issues: list[str] = []
        total_weekly_minutes = sum(s.duration_minutes for slots in active_by_day.values() for s in slots)

        ins_minutes: dict[int, int] = defaultdict(int)
        sec_minutes: dict[int, int] = defaultdict(int)
        lab_minutes_required = 0

        for sess in sessions:
            c = sess.course
            ins_minutes[c.instructor_id] += c.session_duration_minutes
            sec_minutes[c.section_id] += c.session_duration_minutes
            if c.is_lab:
                lab_minutes_required += c.session_duration_minutes

        for ins_id, req in ins_minutes.items():
            ins = context.instructors.get(ins_id)
            if not ins:
                issues.append(f"Missing instructor ID {ins_id}.")
                continue
            avail_min = sum(
                s.duration_minutes
                for slots in active_by_day.values()
                for s in slots
                if ins.is_available_for_slot(s.id)
            )
            if req > avail_min:
                issues.append(
                    f"Instructor {ins.name} requires {req} min/week but is only available for {avail_min} min/week."
                )

        for sec_id, req in sec_minutes.items():
            sec = context.sections.get(sec_id)
            if sec and req > total_weekly_minutes:
                issues.append(
                    f"Section {sec.code} requires {req} min/week, exceeding total weekly capacity of {total_weekly_minutes} min."
                )

        lab_rooms = [r for r in context.classrooms.values() if r.is_available and r.supports_lab()]
        total_lab_capacity_minutes = len(lab_rooms) * total_weekly_minutes
        if lab_minutes_required > total_lab_capacity_minutes:
            issues.append(
                f"Lab courses require {lab_minutes_required} min/week, but available labs only provide {total_lab_capacity_minutes} min/week."
            )
        return issues

    @staticmethod
    def _build_post_infeasibility_hints(
        sessions: list[_SessionSpec],
        context: SchedulingContext,
        active_by_day: dict[str, list[TimeSlotDomain]],
    ) -> list[str]:
        hints = [
            "No feasible timetable satisfies all hard constraints simultaneously.",
        ]
        lab_rooms = sum(1 for r in context.classrooms.values() if r.is_available and r.supports_lab())
        lab_sessions = sum(1 for s in sessions if s.course.is_lab)
        if lab_sessions and lab_rooms <= 1:
            hints.append(
                f"Only {lab_rooms} laboratory room(s) available for {lab_sessions} lab session(s). Consider adding another lab or expanding time slots."
            )
        hints.append(
            "Check for instructors with very narrow availability windows, tight room capacities, or too many required weekly sessions."
        )
        return hints
