"""Abstract base class for independent timetable validation rules (OCP / LSP)."""
from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.entities import Conflict, SchedulingContext, TimetableEntryDomain


class ValidationRule(ABC):
    """Single scheduling constraint rule returning detected conflicts."""

    rule_name: str = "unnamed_rule"

    @abstractmethod
    def validate(
        self,
        entries: list[TimetableEntryDomain],
        context: SchedulingContext,
    ) -> list[Conflict]:
        """Evaluate the rule against the full list of timetable entries."""
