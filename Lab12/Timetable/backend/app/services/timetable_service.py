"""Core TimetableService orchestrating generation, validation, manual editing, and versioning."""
from __future__ import annotations

from datetime import UTC, datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.constants import (
    DEFAULT_STRATEGY,
    SEVERITY_ERROR,
    SEVERITY_SUCCESS,
    SEVERITY_WARNING,
    STATUS_APPROVED,
    STATUS_INVALID,
    STATUS_VALID,
    WEEKDAY_ORDER,
)
from app.core.exceptions import (
    InfeasibleScheduleError,
    NotFoundError,
    ValidationConflictError,
)
from app.domain.entities import ValidationReport, parse_time_to_minutes
from app.models.timetable_entry import TimetableEntry
from app.models.timetable_version import TimetableVersion
from app.repositories import (
    ClassroomRepository,
    InstructorRepository,
    TimetableRepository,
)
from app.scheduler import CPSATScheduler, QualityScorer, StrategyFactory
from app.services.domain_mapper import build_scheduling_context, entry_orm_to_domain
from app.services.event_bus import EventBus, build_event_bus
from app.validators import ConstraintValidator, build_default_validator


class TimetableService:
    """High-level orchestration service using DIP abstractions."""

    def __init__(
        self,
        db: Session,
        scheduler: CPSATScheduler | None = None,
        validator: ConstraintValidator | None = None,
        event_bus: EventBus | None = None,
    ) -> None:
        self.db = db
        self.repo = TimetableRepository(db)
        self.scheduler = scheduler or CPSATScheduler()
        self.validator = validator or build_default_validator()
        self.scorer = QualityScorer()
        self.event_bus = event_bus or build_event_bus(db)

    def serialize_entry(self, entry: TimetableEntry) -> dict[str, Any]:
        return {
            "id": entry.id,
            "version_id": entry.version_id,
            "course_id": entry.course_id,
            "course_code": entry.course.course_code if entry.course else "",
            "course_title": entry.course.title if entry.course else "",
            "is_lab": bool(entry.course.is_lab) if entry.course else False,
            "instructor_id": entry.instructor_id,
            "instructor_name": entry.instructor.name if entry.instructor else "",
            "classroom_id": entry.classroom_id,
            "room_number": entry.classroom.room_number if entry.classroom else "",
            "room_type": entry.classroom.room_type if entry.classroom else "",
            "room_capacity": entry.classroom.capacity if entry.classroom else 0,
            "section_id": entry.section_id,
            "section_code": entry.section.code if entry.section else "",
            "student_count": entry.section.student_count if entry.section else 0,
            "session_number": entry.session_number,
            "day": entry.day,
            "start_time": entry.start_time,
            "end_time": entry.end_time,
            "is_manual_override": entry.is_manual_override,
            "notes": entry.notes,
        }

    def serialize_version_summary(self, version: TimetableVersion) -> dict[str, Any]:
        return {
            "id": version.id,
            "name": version.name,
            "description": version.description,
            "status": version.status,
            "strategy": version.strategy,
            "solver_status": version.solver_status,
            "solve_time_ms": round(version.solve_time_ms, 2),
            "quality_score": round(version.quality_score, 2),
            "baseline_score": round(version.baseline_score, 2) if version.baseline_score is not None else None,
            "conflict_count": version.conflict_count,
            "entry_count": len(version.entries) if version.entries is not None else 0,
            "is_active": version.is_active,
            "is_approved": version.is_approved,
            "created_at": version.created_at,
            "updated_at": version.updated_at,
        }

    def get_version_detail(self, version_id: int) -> dict[str, Any]:
        version = self.repo.get_version_with_entries(version_id)
        if not version:
            raise NotFoundError("Timetable version", version_id)
        context = build_scheduling_context(self.db)
        domain_entries = [entry_orm_to_domain(e) for e in version.entries]
        report = self.validator.validate(domain_entries, context)
        metrics = self.scorer.score(domain_entries, context).to_dict()

        sorted_entries = sorted(
            version.entries,
            key=lambda e: (WEEKDAY_ORDER.get(e.day, 99), e.start_time, e.section.code if e.section else ""),
        )
        summary = self.serialize_version_summary(version)
        summary["entries"] = [self.serialize_entry(e) for e in sorted_entries]
        summary["validation"] = report.to_dict()
        summary["quality_metrics"] = metrics
        return summary

    def get_active_version_detail(self) -> dict[str, Any] | None:
        active = self.repo.get_active_version()
        if not active:
            versions = self.repo.list_versions()
            if not versions:
                return None
            active = versions[0]
        return self.get_version_detail(active.id)

    def generate_and_save(
        self,
        name: str = "",
        description: str = "",
        strategy_name: str = DEFAULT_STRATEGY,
        time_limit_seconds: float = 15.0,
        compute_baseline: bool = True,
    ) -> dict[str, Any]:
        context = build_scheduling_context(self.db)
        strategy = StrategyFactory.create(strategy_name)
        result = self.scheduler.generate(
            context=context,
            strategy=strategy,
            compute_baseline=compute_baseline,
            time_limit_seconds=time_limit_seconds,
        )

        if not result.feasible:
            self.event_bus.publish(
                "timetable_infeasible",
                f"Generation failed ({result.solver_status}) using '{strategy.name}' strategy.",
                SEVERITY_WARNING,
            )
            self.db.commit()
            raise InfeasibleScheduleError(
                "No feasible timetable could be generated with the current constraints.",
                diagnostics=result.diagnostics,
            )

        # Independent conflict validation (LO3 / FR08)
        report = self.validator.validate(result.entries, context)
        status = STATUS_VALID if report.is_valid else STATUS_INVALID
        existing_count = len(self.repo.list_versions())
        final_name = name.strip() if name and name.strip() else f"Timetable v{existing_count + 1} ({strategy.display_name})"

        version = TimetableVersion(
            name=final_name,
            description=description.strip() or strategy.describe(),
            status=status,
            strategy=strategy.name,
            solver_status=result.solver_status,
            solve_time_ms=result.solve_time_ms,
            quality_score=result.quality_metrics.get("quality_score", 0.0),
            baseline_score=result.baseline_quality_score,
            conflict_count=report.conflict_count,
            is_active=True,
            is_approved=False,
        )
        self.repo.set_active_version(-1)  # clear active flag on others
        self.repo.add(version)

        for item in result.entries:
            self.db.add(
                TimetableEntry(
                    version_id=version.id,
                    course_id=item.course_id,
                    instructor_id=item.instructor_id,
                    classroom_id=item.classroom_id,
                    section_id=item.section_id,
                    session_number=item.session_number,
                    day=item.day,
                    start_time=item.start_time,
                    end_time=item.end_time,
                    is_manual_override=False,
                )
            )
        self.db.flush()

        self.event_bus.publish(
            "timetable_generated",
            f"Generated '{final_name}' ({len(result.entries)} sessions, {result.solver_status}, score {version.quality_score:.1f}/100, {report.conflict_count} conflicts).",
            SEVERITY_SUCCESS if report.is_valid else SEVERITY_ERROR,
        )
        self.db.commit()
        return self.get_version_detail(version.id)

    def validate_version(self, version_id: int) -> ValidationReport:
        version = self.repo.get_version_with_entries(version_id)
        if not version:
            raise NotFoundError("Timetable version", version_id)
        context = build_scheduling_context(self.db)
        report = self.validator.validate([entry_orm_to_domain(e) for e in version.entries], context)

        # Keep persisted status synchronized; never allow invalid version to remain approved
        version.conflict_count = report.conflict_count
        if not report.is_valid:
            version.is_approved = False
            version.status = STATUS_INVALID
        elif version.status != STATUS_APPROVED:
            version.status = STATUS_VALID
        version.updated_at = datetime.now(UTC)
        self.db.commit()
        return report

    def update_entry(
        self,
        version_id: int,
        entry_id: int,
        day: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
        classroom_id: int | None = None,
        instructor_id: int | None = None,
        notes: str | None = None,
        override_tag: str = "Manual edit",
    ) -> dict[str, Any]:
        version = self.repo.get_version_with_entries(version_id)
        if not version:
            raise NotFoundError("Timetable version", version_id)

        target = next((e for e in version.entries if e.id == entry_id), None)
        if not target:
            raise NotFoundError("Timetable entry", entry_id)

        new_day = day.strip() if day else target.day
        new_start = start_time or target.start_time
        new_end = end_time or target.end_time
        if parse_time_to_minutes(new_end) <= parse_time_to_minutes(new_start):
            raise ValidationConflictError("end_time must be strictly after start_time.")

        new_room_id = classroom_id if classroom_id is not None else target.classroom_id
        new_ins_id = instructor_id if instructor_id is not None else target.instructor_id

        if not ClassroomRepository(self.db).get_by_id(new_room_id):
            raise NotFoundError("Classroom", new_room_id)
        if not InstructorRepository(self.db).get_by_id(new_ins_id):
            raise NotFoundError("Instructor", new_ins_id)

        proposed = entry_orm_to_domain(target)
        proposed.day = new_day
        proposed.start_time = new_start
        proposed.end_time = new_end
        proposed.classroom_id = new_room_id
        proposed.instructor_id = new_ins_id

        context = build_scheduling_context(self.db)
        existing_domain = [entry_orm_to_domain(e) for e in version.entries]
        report = self.validator.validate_proposed_edit(existing_domain, proposed, context)

        if not report.is_valid:
            # Never silently accept an invalid edit (FR07)
            self.event_bus.publish(
                "edit_rejected",
                f"Rejected edit to {target.course.course_code if target.course else entry_id}: {report.conflict_count} conflict(s).",
                SEVERITY_WARNING,
            )
            self.db.commit()
            raise ValidationConflictError(
                f"Proposed edit creates {report.conflict_count} scheduling conflict(s) and was rejected.",
                conflicts=[c.to_dict() for c in report.conflicts],
            )

        target.day = new_day
        target.start_time = new_start
        target.end_time = new_end
        target.classroom_id = new_room_id
        target.instructor_id = new_ins_id
        target.is_manual_override = True
        target.notes = notes if notes is not None else override_tag

        # Recompute quality metrics & status
        updated_domain = [entry_orm_to_domain(e) for e in version.entries]
        metrics = self.scorer.score(updated_domain, context)
        version.quality_score = metrics.quality_score
        version.conflict_count = 0
        if version.status != STATUS_APPROVED:
            version.status = STATUS_VALID
        version.updated_at = datetime.now(UTC)

        self.event_bus.publish(
            "entry_edited",
            f"Updated {target.course.course_code if target.course else entry_id} → {new_day} {new_start}–{new_end} ({override_tag}).",
            SEVERITY_SUCCESS,
        )
        self.db.commit()
        return self.get_version_detail(version_id)

    def approve_version(self, version_id: int) -> dict[str, Any]:
        version = self.repo.get_version_with_entries(version_id)
        if not version:
            raise NotFoundError("Timetable version", version_id)
        context = build_scheduling_context(self.db)
        report = self.validator.validate([entry_orm_to_domain(e) for e in version.entries], context)
        if not report.is_valid:
            version.is_approved = False
            version.status = STATUS_INVALID
            version.conflict_count = report.conflict_count
            self.db.commit()
            raise ValidationConflictError(
                f"Cannot approve timetable: {report.conflict_count} unresolved conflict(s) detected.",
                conflicts=[c.to_dict() for c in report.conflicts],
            )
        version.is_approved = True
        version.status = STATUS_APPROVED
        version.conflict_count = 0
        self.repo.set_active_version(version_id)
        version.updated_at = datetime.now(UTC)
        self.event_bus.publish(
            "timetable_approved",
            f"Approved timetable '{version.name}' with 0 conflicts.",
            SEVERITY_SUCCESS,
        )
        self.db.commit()
        return self.get_version_detail(version_id)

    def activate_version(self, version_id: int) -> dict[str, Any]:
        version = self.repo.get_by_id(version_id)
        if not version:
            raise NotFoundError("Timetable version", version_id)
        self.repo.set_active_version(version_id)
        self.event_bus.publish("version_restored", f"Activated timetable '{version.name}'.", "info")
        self.db.commit()
        return self.get_version_detail(version_id)

    def delete_version(self, version_id: int) -> None:
        version = self.repo.get_by_id(version_id)
        if not version:
            raise NotFoundError("Timetable version", version_id)
        name = version.name
        self.repo.delete(version)
        self.event_bus.publish("version_deleted", f"Deleted timetable '{name}'.", "info")
        self.db.commit()
