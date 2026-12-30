"""Human-in-the-loop AI Timetable Assistant service.

Guarantees safety:
1. AI never writes directly to the database or bypasses ConstraintValidator.
2. Every proposal is validated by backend rules BEFORE user review.
3. Applying a change requires explicit user confirmation and re-validates.
"""
from __future__ import annotations

import logging
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from app.ai.adapters import AIProviderFactory, FallbackRuleAdapter
from app.ai.base import AIActionPayload, AIProviderAdapter
from app.core.config import get_settings
from app.core.constants import SEVERITY_INFO, SEVERITY_SUCCESS, WEEKDAY_ORDER
from app.core.exceptions import NotFoundError
from app.domain.entities import (
    SchedulingContext,
    TimetableEntryDomain,
    parse_time_to_minutes,
)
from app.repositories import TimetableRepository
from app.services.domain_mapper import build_scheduling_context, entry_orm_to_domain
from app.services.event_bus import build_event_bus
from app.services.timetable_service import TimetableService
from app.validators import ConstraintValidator, build_default_validator

logger = logging.getLogger(__name__)


@dataclass
class _StoredProposal:
    proposal_id: str
    version_id: int
    action_type: str
    entry_id: int | None = None
    changes: dict[str, Any] = field(default_factory=dict)
    strategy: str | None = None
    summary: str = ""
    validation_valid: bool = False


# In-memory store for pending user-confirmed proposals (never persisted unconfirmed)
_PENDING_PROPOSALS: dict[str, _StoredProposal] = {}


class AITimetableAssistant:
    """Coordinates AI interpretation, independent validation, and confirmed application."""

    def __init__(
        self,
        db: Session,
        adapter: AIProviderAdapter | None = None,
        validator: ConstraintValidator | None = None,
    ) -> None:
        self.db = db
        self.settings = get_settings()
        self.adapter = adapter or AIProviderFactory.create(self.settings)
        self.validator = validator or build_default_validator()

    def propose(self, prompt: str, version_id: int | None = None) -> dict[str, Any]:
        tt_repo = TimetableRepository(self.db)
        version = (
            tt_repo.get_version_with_entries(version_id)
            if version_id is not None
            else tt_repo.get_active_version()
        )
        if version and version_id is None:
            version = tt_repo.get_version_with_entries(version.id)

        context = build_scheduling_context(self.db)
        context_summary = self._summarize_context(context)

        used_fallback_after_error = False
        try:
            payload: AIActionPayload = self.adapter.interpret(prompt, context_summary)
        except Exception as exc:
            logger.warning("Live AI provider failed (%s); falling back to offline adapter.", exc)
            payload = FallbackRuleAdapter().interpret(prompt, context_summary)
            payload.provider_label = "Fallback Mode (Live AI Request Failed — Using Offline Rules)"
            used_fallback_after_error = True

        response: dict[str, Any] = {
            "proposal_id": None,
            "action_type": payload.action_type,
            "summary": payload.summary,
            "reasoning": payload.reasoning,
            "provider_label": payload.provider_label,
            "is_fallback": payload.is_fallback or used_fallback_after_error,
            "confidence": payload.confidence,
            "version_id": version.id if version else None,
            "proposed_change": None,
            "alternatives": [],
            "validation": None,
            "can_apply": False,
        }

        if payload.action_type == "clarify":
            return response

        if payload.action_type == "optimize_strategy":
            strategy = payload.recommended_strategy or "compact_students"
            pid = str(uuid.uuid4())
            _PENDING_PROPOSALS[pid] = _StoredProposal(
                proposal_id=pid,
                version_id=version.id if version else 0,
                action_type="optimize_strategy",
                strategy=strategy,
                summary=payload.summary,
                validation_valid=True,
            )
            response.update({
                "proposal_id": pid,
                "can_apply": True,
                "proposed_change": {
                    "type": "regenerate_timetable",
                    "strategy": strategy,
                    "description": f"Re-run OR-Tools CP-SAT using '{strategy}' optimization strategy.",
                },
            })
            return response

        if not version:
            response["action_type"] = "clarify"
            response["summary"] = "No timetable exists yet. Generate a timetable first before requesting edits or slot searches."
            return response

        entries_domain = [entry_orm_to_domain(e) for e in version.entries]

        if payload.action_type == "explain_conflict":
            report = self.validator.validate(entries_domain, context)
            response["validation"] = report.to_dict()
            if report.is_valid:
                response["summary"] = "The active timetable has 0 hard-constraint conflicts."
                return response
            alternatives = self._find_conflict_alternatives(version.entries, entries_domain, context, report)
            response["alternatives"] = alternatives
            response["summary"] = f"Detected {report.conflict_count} conflict(s) and found {len(alternatives)} validated alternative(s)."
            if alternatives:
                best = alternatives[0]
                pid = str(uuid.uuid4())
                _PENDING_PROPOSALS[pid] = _StoredProposal(
                    proposal_id=pid,
                    version_id=version.id,
                    action_type="move_entry",
                    entry_id=best["entry_id"],
                    changes=best["changes"],
                    summary=best["description"],
                    validation_valid=True,
                )
                response["proposal_id"] = pid
                response["proposed_change"] = best
                response["can_apply"] = True
            return response

        # move_entry or find_slot
        target_entry = self._match_entry(version.entries, payload.course_hint)
        if not target_entry:
            response["action_type"] = "clarify"
            response["summary"] = f"Could not find a scheduled entry matching '{payload.course_hint or 'requested course'}' in '{version.name}'."
            return response

        candidates = self._find_valid_slots_for_entry(
            target_entry,
            entries_domain,
            context,
            target_day=payload.target_day,
            target_time_window=payload.target_time_window,
            target_room_hint=payload.target_room_hint,
        )

        if not candidates:
            # Show why the direct requested slot failed if possible
            response["summary"] = (
                f"No conflict-free placement found for {target_entry.course.course_code} "
                f"matching your requested constraints."
            )
            response["validation"] = {
                "is_valid": False,
                "conflict_count": 1,
                "conflicts": [{
                    "conflict_type": "no_valid_slot",
                    "severity": "error",
                    "message": "Every candidate matching the requested day/time/room violated at least one hard constraint (C1–C6).",
                    "suggestion": "Try broadening the day or time window, or allow the scheduler to re-optimize.",
                }],
                "checked_rules": [r.rule_name for r in self.validator.rules],
            }
            return response

        best = candidates[0]
        pid = str(uuid.uuid4())
        _PENDING_PROPOSALS[pid] = _StoredProposal(
            proposal_id=pid,
            version_id=version.id,
            action_type="move_entry",
            entry_id=target_entry.id,
            changes=best["changes"],
            summary=best["description"],
            validation_valid=True,
        )
        response.update({
            "proposal_id": pid,
            "proposed_change": best,
            "alternatives": candidates[:5],
            "validation": best["validation"],
            "can_apply": True,
            "summary": best["description"],
        })
        return response

    def apply_proposal(self, proposal_id: str, confirmed: bool = True) -> dict[str, Any]:
        proposal = _PENDING_PROPOSALS.pop(proposal_id, None)
        if not proposal:
            raise NotFoundError("AI proposal (it may have expired or already been handled)", proposal_id)

        if not confirmed:
            build_event_bus(self.db).publish(
                "ai_proposal_rejected",
                f"User rejected AI proposal: {proposal.summary}",
                SEVERITY_INFO,
            )
            self.db.commit()
            return {"applied": False, "message": "Proposed change was rejected. Timetable remains unchanged."}

        tt_service = TimetableService(self.db, validator=self.validator)
        if proposal.action_type == "optimize_strategy":
            detail = tt_service.generate_and_save(
                name=f"AI-Suggested ({proposal.strategy})",
                description=f"Generated after user confirmed AI assistant suggestion: {proposal.summary}",
                strategy_name=proposal.strategy or "balanced",
                compute_baseline=True,
            )
            return {
                "applied": True,
                "message": f"Generated new timetable '{detail['name']}' using '{proposal.strategy}' strategy.",
                "timetable": detail,
            }

        # Re-validate and apply via TimetableService (never bypasses rules!)
        detail = tt_service.update_entry(
            version_id=proposal.version_id,
            entry_id=proposal.entry_id,  # type: ignore[arg-type]
            day=proposal.changes.get("day"),
            start_time=proposal.changes.get("start_time"),
            end_time=proposal.changes.get("end_time"),
            classroom_id=proposal.changes.get("classroom_id"),
            instructor_id=proposal.changes.get("instructor_id"),
            override_tag="AI-assisted change (confirmed & validated)",
        )
        build_event_bus(self.db).publish(
            "ai_action_applied",
            f"Applied validated AI suggestion: {proposal.summary}",
            SEVERITY_SUCCESS,
        )
        self.db.commit()
        return {
            "applied": True,
            "message": f"Applied and verified: {proposal.summary}",
            "timetable": detail,
        }

    def _find_valid_slots_for_entry(
        self,
        entry,
        all_entries: list[TimetableEntryDomain],
        context: SchedulingContext,
        target_day: str | None = None,
        target_time_window: str | None = None,
        target_room_hint: str | None = None,
    ) -> list[dict[str, Any]]:
        course = context.courses[entry.course_id]
        section = context.sections[entry.section_id]
        duration = course.session_duration_minutes

        # Group contiguous non-break slots by day
        by_day: dict[str, list] = defaultdict(list)
        for s in context.active_slots:
            by_day[s.day].append(s)
        for day in by_day:
            by_day[day].sort(key=lambda s: s.start_minutes)

        rooms = [
            r for r in context.classrooms.values()
            if r.can_host(section, course.required_room_type, course.is_lab)
        ]
        if target_room_hint:
            exact = [r for r in rooms if r.room_number.lower() == target_room_hint.lower()]
            if exact:
                rooms = exact
        rooms.sort(key=lambda r: (r.id != entry.classroom_id, r.capacity))

        results: list[dict[str, Any]] = []
        days_to_check = [d for d in sorted(by_day.keys(), key=lambda x: WEEKDAY_ORDER.get(x, 99))]
        if target_day:
            filtered = [d for d in days_to_check if d.lower() == target_day.lower()]
            if filtered:
                days_to_check = filtered

        for day in days_to_check:
            slots = by_day[day]
            for i in range(len(slots)):
                total = slots[i].duration_minutes
                j = i
                while j + 1 < len(slots) and total < duration:
                    if slots[j].end_minutes != slots[j + 1].start_minutes:
                        break
                    j += 1
                    total += slots[j].duration_minutes
                if total != duration:
                    continue
                st, et = slots[i].start_time, slots[j].end_time
                st_min = parse_time_to_minutes(st)
                if target_time_window == "morning" and st_min >= 12 * 60 + 30:
                    continue
                if target_time_window == "afternoon" and st_min < 12 * 60:
                    continue
                if target_time_window and ":" in target_time_window and st != target_time_window:
                    continue

                for room in rooms:
                    # Skip exact no-op
                    if day == entry.day and st == entry.start_time and room.id == entry.classroom_id:
                        continue
                    proposed = entry_orm_to_domain(entry)
                    proposed.day = day
                    proposed.start_time = st
                    proposed.end_time = et
                    proposed.classroom_id = room.id
                    report = self.validator.validate_proposed_edit(all_entries, proposed, context)
                    if report.is_valid:
                        results.append({
                            "entry_id": entry.id,
                            "course_code": course.course_code,
                            "from": f"{entry.day} {entry.start_time}–{entry.end_time} ({context.classrooms[entry.classroom_id].room_number})",
                            "to": f"{day} {st}–{et} ({room.room_number})",
                            "description": f"Move {course.course_code} from {entry.day} {entry.start_time}–{entry.end_time} to {day} {st}–{et} in {room.room_number}.",
                            "changes": {
                                "day": day,
                                "start_time": st,
                                "end_time": et,
                                "classroom_id": room.id,
                            },
                            "validation": report.to_dict(),
                        })
                        if len(results) >= 6:
                            return results
                        break  # one best room per slot block for variety
        return results

    def _find_conflict_alternatives(self, orm_entries, domain_entries, context, report) -> list[dict[str, Any]]:
        involved_ids: set[int] = set()
        for conflict in report.conflicts:
            involved_ids.update(conflict.entry_ids)
        alternatives: list[dict[str, Any]] = []
        for e in orm_entries:
            if e.id in involved_ids:
                alts = self._find_valid_slots_for_entry(e, domain_entries, context)
                alternatives.extend(alts[:2])
                if len(alternatives) >= 5:
                    break
        return alternatives

    @staticmethod
    def _match_entry(orm_entries, course_hint: str | None):
        if not course_hint:
            return None
        hint = course_hint.strip().lower()
        for e in orm_entries:
            if e.course and e.course.course_code.lower() == hint:
                return e
        for e in orm_entries:
            if e.course and hint in e.course.title.lower():
                return e
        return None

    @staticmethod
    def _summarize_context(context: SchedulingContext) -> dict[str, Any]:
        return {
            "courses": [
                {
                    "course_code": c.course_code,
                    "title": c.title,
                    "is_lab": c.is_lab,
                    "duration_min": c.session_duration_minutes,
                }
                for c in context.courses.values()
            ],
            "classrooms": [
                {"room_number": r.room_number, "room_type": r.room_type, "capacity": r.capacity}
                for r in context.classrooms.values()
            ],
            "days": sorted({s.day for s in context.active_slots}, key=lambda d: WEEKDAY_ORDER.get(d, 99)),
        }
