"""AI-assisted timetable assistant package (Adapter + Factory + independent validation)."""
from app.ai.adapters import (
    AIProviderFactory,
    FallbackRuleAdapter,
    GeminiAdapter,
    OpenAIAdapter,
)
from app.ai.assistant_service import AITimetableAssistant
from app.ai.base import AIActionPayload, AIProviderAdapter

__all__ = [
    "AIActionPayload",
    "AIProviderAdapter",
    "AIProviderFactory",
    "AITimetableAssistant",
    "FallbackRuleAdapter",
    "GeminiAdapter",
    "OpenAIAdapter",
]
