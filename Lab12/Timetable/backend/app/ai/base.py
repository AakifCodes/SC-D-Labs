"""Abstract adapter contract for AI providers (Adapter Pattern / DIP)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class AIActionPayload:
    """Structured proposed action returned by any AI provider adapter."""

    action_type: str  # "move_entry" | "find_slot" | "optimize_strategy" | "explain_conflict" | "clarify"
    summary: str
    reasoning: str
    provider_label: str
    is_fallback: bool
    confidence: str = "medium"
    course_hint: str | None = None
    target_day: str | None = None
    target_time_window: str | None = None  # "morning" | "afternoon" | "HH:MM"
    target_room_hint: str | None = None
    recommended_strategy: str | None = None
    raw_meta: dict[str, Any] = field(default_factory=dict)


class AIProviderAdapter(ABC):
    """Uniform interface across LLM providers and deterministic fallback mode."""

    provider_name: str = "base"
    is_fallback: bool = True

    @abstractmethod
    def interpret(self, prompt: str, context_summary: dict[str, Any]) -> AIActionPayload:
        """Convert a natural language scheduling request into a structured proposal."""
