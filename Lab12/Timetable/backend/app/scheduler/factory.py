"""Factory for instantiating scheduling strategies (Factory Pattern)."""
from __future__ import annotations

from app.core.constants import DEFAULT_STRATEGY
from app.scheduler.base import SchedulingStrategy
from app.scheduler.strategies import (
    BalancedStrategy,
    CompactStudentStrategy,
    FeasibilityOnlyStrategy,
    PreferenceFirstStrategy,
)


class StrategyFactory:
    """Registry-backed factory keeping strategy selection extensible (OCP)."""

    _REGISTRY: dict[str, type[SchedulingStrategy]] = {
        BalancedStrategy.name: BalancedStrategy,
        CompactStudentStrategy.name: CompactStudentStrategy,
        PreferenceFirstStrategy.name: PreferenceFirstStrategy,
        FeasibilityOnlyStrategy.name: FeasibilityOnlyStrategy,
    }

    @classmethod
    def create(cls, name: str | None) -> SchedulingStrategy:
        key = (name or DEFAULT_STRATEGY).strip().lower()
        strategy_cls = cls._REGISTRY.get(key)
        if strategy_cls is None:
            raise ValueError(
                f"Unknown scheduling strategy '{name}'. Available: {', '.join(cls._REGISTRY.keys())}."
            )
        return strategy_cls()

    @classmethod
    def list_strategies(cls) -> list[dict]:
        """Return user-selectable optimization strategies."""
        return [
            s_cls().to_dict()
            for key, s_cls in cls._REGISTRY.items()
            if key != FeasibilityOnlyStrategy.name
        ]
