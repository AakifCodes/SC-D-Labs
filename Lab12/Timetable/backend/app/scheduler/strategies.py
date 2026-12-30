"""Concrete scheduling optimization strategies (Strategy Pattern)."""
from __future__ import annotations

from app.scheduler.base import OptimizationWeights, SchedulingStrategy


class BalancedStrategy(SchedulingStrategy):
    name = "balanced"
    display_name = "Balanced Quality"

    def get_weights(self) -> OptimizationWeights:
        return OptimizationWeights(
            preferred_slot_bonus=12,
            same_day_spread_penalty=25,
            section_gap_penalty=10,
            instructor_gap_penalty=6,
            room_fit_bonus=4,
        )

    def describe(self) -> str:
        return (
            "Balances compact student schedules, evenly distributed weekly courses, "
            "instructor slot preferences, and right-sized room assignments."
        )


class CompactStudentStrategy(SchedulingStrategy):
    name = "compact_students"
    display_name = "Compact Student Day"

    def get_weights(self) -> OptimizationWeights:
        return OptimizationWeights(
            preferred_slot_bonus=6,
            same_day_spread_penalty=15,
            section_gap_penalty=25,
            instructor_gap_penalty=8,
            room_fit_bonus=4,
        )

    def describe(self) -> str:
        return (
            "Strongly minimizes idle waiting gaps between classes for student sections "
            "while still honoring all hard constraints."
        )


class PreferenceFirstStrategy(SchedulingStrategy):
    name = "preference_first"
    display_name = "Instructor Preference First"

    def get_weights(self) -> OptimizationWeights:
        return OptimizationWeights(
            preferred_slot_bonus=28,
            same_day_spread_penalty=18,
            section_gap_penalty=6,
            instructor_gap_penalty=6,
            room_fit_bonus=3,
        )

    def describe(self) -> str:
        return (
            "Prioritizes scheduling instructors inside their preferred time slots "
            "alongside reasonable weekly course distribution."
        )


class FeasibilityOnlyStrategy(SchedulingStrategy):
    """Used internally to compute an unoptimized baseline score for comparison."""

    name = "feasibility_only"
    display_name = "Feasibility Only (Baseline)"

    def get_weights(self) -> OptimizationWeights:
        return OptimizationWeights(
            preferred_slot_bonus=0,
            same_day_spread_penalty=0,
            section_gap_penalty=0,
            instructor_gap_penalty=0,
            room_fit_bonus=0,
        )

    def describe(self) -> str:
        return "Finds any valid conflict-free schedule with no soft optimization objective."
