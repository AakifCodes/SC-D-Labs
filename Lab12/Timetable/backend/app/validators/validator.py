"""Composite ConstraintValidator executing all registered ValidationRules."""
from __future__ import annotations

from app.domain.entities import (
    Conflict,
    SchedulingContext,
    TimetableEntryDomain,
    ValidationReport,
)
from app.validators.base import ValidationRule
from app.validators.rules import (
    ClassroomCapacityRule,
    ClassroomConflictRule,
    InstructorAvailabilityRule,
    InstructorConflictRule,
    LabRequirementRule,
    SectionConflictRule,
)


class ConstraintValidator:
    """Runs an extensible collection of independent scheduling ValidationRules."""

    def __init__(self, rules: list[ValidationRule] | None = None) -> None:
        self.rules: list[ValidationRule] = list(rules) if rules is not None else []

    def add_rule(self, rule: ValidationRule) -> None:
        """Open/Closed extension point: register an additional rule."""
        self.rules.append(rule)

    def validate(
        self,
        entries: list[TimetableEntryDomain],
        context: SchedulingContext,
    ) -> ValidationReport:
        all_conflicts: list[Conflict] = []
        checked: list[str] = []
        for rule in self.rules:
            checked.append(rule.rule_name)
            all_conflicts.extend(rule.validate(entries, context))

        has_errors = any(c.severity == "error" for c in all_conflicts)
        return ValidationReport(
            is_valid=not has_errors,
            conflicts=all_conflicts,
            checked_rules=checked,
        )

    def validate_proposed_edit(
        self,
        existing_entries: list[TimetableEntryDomain],
        proposed_entry: TimetableEntryDomain,
        context: SchedulingContext,
    ) -> ValidationReport:
        """Validate a timetable snapshot with a single entry replaced or added."""
        updated: list[TimetableEntryDomain] = []
        replaced = False
        for entry in existing_entries:
            if proposed_entry.id is not None and entry.id == proposed_entry.id:
                updated.append(proposed_entry)
                replaced = True
            else:
                updated.append(entry)
        if not replaced:
            updated.append(proposed_entry)
        return self.validate(updated, context)


def build_default_validator() -> ConstraintValidator:
    """Construct the standard validator enforcing all six mandatory constraints."""
    return ConstraintValidator(
        rules=[
            InstructorConflictRule(),
            ClassroomConflictRule(),
            SectionConflictRule(),
            InstructorAvailabilityRule(),
            ClassroomCapacityRule(),
            LabRequirementRule(),
        ]
    )
