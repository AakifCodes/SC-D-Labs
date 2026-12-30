"""Unit tests for OR-Tools CP-SAT scheduler, manual edit validation, approval, AI assistant, and exports."""
from __future__ import annotations

import unittest

from app.ai import AITimetableAssistant, FallbackRuleAdapter
from app.core.exceptions import InfeasibleScheduleError, ValidationConflictError
from app.models import Classroom, Course, Instructor, StudentSection, TimetableEntry
from app.repositories import ClassroomRepository, CourseRepository, TimetableRepository
from app.scheduler import CPSATScheduler, StrategyFactory
from app.services.demo_service import DemoService
from app.services.domain_mapper import build_scheduling_context
from app.services.export_service import ExportService
from app.services.timetable_service import TimetableService
from app.validators import build_default_validator
from tests.test_base import IsolatedDBTestCase


class TestSchedulerAndServices(IsolatedDBTestCase):
    def test_valid_timetable_generation_with_sample_data(self) -> None:
        service = TimetableService(self.db)
        detail = service.generate_and_save(
            name="Test Valid Timetable",
            strategy_name="balanced",
            compute_baseline=True,
        )
        self.assertEqual(detail["conflict_count"], 0)
        self.assertTrue(detail["validation"]["is_valid"])
        self.assertEqual(detail["status"], "valid")
        self.assertIn(detail["solver_status"], ("OPTIMAL", "FEASIBLE"))
        # Sample data: 7 lecture courses * 2 + 3 lab courses * 1 = 17 sessions
        self.assertEqual(len(detail["entries"]), 17)
        # All lab courses must be assigned to Laboratory rooms
        for e in detail["entries"]:
            if e["is_lab"]:
                self.assertEqual(e["room_type"], "Laboratory")

    def test_infeasible_schedule_detected(self) -> None:
        # Remove all Laboratory rooms so lab courses become impossible
        for room in ClassroomRepository(self.db).list_ordered():
            if room.room_type == "Laboratory":
                room.is_available = False
        self.db.commit()

        service = TimetableService(self.db)
        with self.assertRaises(InfeasibleScheduleError) as ctx:
            service.generate_and_save(strategy_name="balanced")
        self.assertTrue(len(ctx.exception.details["diagnostics"]) > 0)

    def test_invalid_manual_edit_rejected(self) -> None:
        service = TimetableService(self.db)
        detail = service.generate_and_save(name="Edit Test")
        e1, e2 = detail["entries"][0], detail["entries"][1]
        # Force e2 to overlap e1 in the exact same room and day/time -> must reject!
        with self.assertRaises(ValidationConflictError) as ctx:
            service.update_entry(
                version_id=detail["id"],
                entry_id=e2["id"],
                day=e1["day"],
                start_time=e1["start_time"],
                end_time=e1["end_time"],
                classroom_id=e1["classroom_id"],
                instructor_id=e1["instructor_id"],
            )
        self.assertTrue(len(ctx.exception.details["conflicts"]) >= 1)

    def test_valid_manual_edit_accepted(self) -> None:
        service = TimetableService(self.db)
        detail = service.generate_and_save(name="Valid Edit Test")
        target = next(e for e in detail["entries"] if not e["is_lab"])
        ctx = build_scheduling_context(self.db)
        assistant = AITimetableAssistant(self.db, adapter=FallbackRuleAdapter())
        proposal = assistant.propose(f"Move {target['course_code']}", version_id=detail["id"])
        self.assertTrue(proposal["can_apply"])
        chg = proposal["proposed_change"]["changes"]
        updated = service.update_entry(
            version_id=detail["id"],
            entry_id=proposal["proposed_change"]["entry_id"],
            day=chg["day"],
            start_time=chg["start_time"],
            end_time=chg["end_time"],
            classroom_id=chg["classroom_id"],
        )
        self.assertTrue(updated["validation"]["is_valid"])
        self.assertEqual(updated["conflict_count"], 0)
        edited = next(e for e in updated["entries"] if e["id"] == proposal["proposed_change"]["entry_id"])
        self.assertTrue(edited["is_manual_override"])

    def test_invalid_timetable_cannot_be_approved(self) -> None:
        demo = DemoService(self.db).create_conflict_demo_version()
        self.assertGreater(demo["conflict_count"], 0)
        service = TimetableService(self.db)
        with self.assertRaises(ValidationConflictError):
            service.approve_version(demo["id"])

    def test_valid_timetable_approval_and_exports(self) -> None:
        service = TimetableService(self.db)
        detail = service.generate_and_save(name="Export Test")
        approved = service.approve_version(detail["id"])
        self.assertTrue(approved["is_approved"])
        self.assertEqual(approved["status"], "approved")

        version_orm = TimetableRepository(self.db).get_version_with_entries(detail["id"])
        exporter = ExportService()
        csv_text = exporter.export_csv(version_orm)
        self.assertIn("Course Code", csv_text)
        self.assertIn("SE201", csv_text)

        pdf_bytes = exporter.export_pdf(version_orm)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))

    def test_ai_assistant_fallback_honesty_and_validation(self) -> None:
        service = TimetableService(self.db)
        detail = service.generate_and_save(name="AI Test")
        assistant = AITimetableAssistant(self.db, adapter=FallbackRuleAdapter())

        prop = assistant.propose("Find an available slot for the database lab", version_id=detail["id"])
        self.assertTrue(prop["is_fallback"])
        self.assertIn("Fallback", prop["provider_label"])
        self.assertTrue(prop["can_apply"])
        self.assertTrue(prop["validation"]["is_valid"])

        # Rejecting proposal leaves schedule untouched
        rej = assistant.apply_proposal(prop["proposal_id"], confirmed=False)
        self.assertFalse(rej["applied"])

        # Re-propose and confirm
        prop2 = assistant.propose("Find an available slot for the database lab", version_id=detail["id"])
        ok = assistant.apply_proposal(prop2["proposal_id"], confirmed=True)
        self.assertTrue(ok["applied"])
        self.assertEqual(ok["timetable"]["conflict_count"], 0)

    def test_all_strategies_produce_valid_schedules(self) -> None:
        ctx = build_scheduling_context(self.db)
        scheduler = CPSATScheduler(time_limit_seconds=10.0)
        validator = build_default_validator()
        for strat_info in StrategyFactory.list_strategies():
            strat = StrategyFactory.create(strat_info["name"])
            res = scheduler.generate(ctx, strategy=strat)
            self.assertTrue(res.feasible, f"Strategy {strat.name} should be feasible")
            report = validator.validate(res.entries, ctx)
            self.assertTrue(report.is_valid, f"Strategy {strat.name} violated hard constraints")


if __name__ == "__main__":
    unittest.main()
