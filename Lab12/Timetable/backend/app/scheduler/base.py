"""Abstract contracts and data structures for scheduling strategies."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.domain.entities import TimetableEntryDomain


@dataclass(frozen=True)
class OptimizationWeights:
    """Integer weights used inside the CP-SAT maximization objective."""

    preferred_slot_bonus: int = 12
    same_day_spread_penalty: int = 25
    section_gap_penalty: int = 10
    instructor_gap_penalty: int = 6
    room_fit_bonus: int = 4


class SchedulingStrategy(ABC):
    """Strategy interface defining soft-constraint optimization preferences."""

    name: str = "base"
    display_name: str = "Base Strategy"

    @abstractmethod
    def get_weights(self) -> OptimizationWeights:
        """Return integer weights for the CP-SAT objective."""

    @abstractmethod
    def describe(self) -> str:
        """Return human-readable explanation of the optimization objective."""

    def to_dict(self) -> dict[str, Any]:
        w = self.get_weights()
        return {
            "name": self.name,
            "display_name": self.display_name,
            "description": self.describe(),
            "weights": {
                "preferred_slot_bonus": w.preferred_slot_bonus,
                "same_day_spread_penalty": w.same_day_spread_penalty,
                "section_gap_penalty": w.section_gap_penalty,
                "instructor_gap_penalty": w.instructor_gap_penalty,
                "room_fit_bonus": w.room_fit_bonus,
            },
        }


@dataclass
class ScheduleResult:
    """Result returned by CPSATScheduler.generate()."""

    feasible: bool
    solver_status: str
    solve_time_ms: float
    entries: list[TimetableEntryDomain] = field(default_factory=list)
    objective_value: float | None = None
    diagnostics: list[str] = field(default_factory=list)
    strategy_name: str = "balanced"
    strategy_description: str = ""
    quality_metrics: dict[str, Any] = field(default_factory=dict)
    baseline_quality_score: float | None = None
