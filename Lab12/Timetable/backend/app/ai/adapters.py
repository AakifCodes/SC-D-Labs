"""Concrete AI provider adapters: OpenAI-compatible, Gemini, and honest Fallback mode."""
from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx

from app.ai.base import AIActionPayload, AIProviderAdapter
from app.core.config import Settings

logger = logging.getLogger(__name__)

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

SYSTEM_PROMPT = (
    "You are a university timetable scheduling assistant. Interpret the user request "
    "and respond strictly with a JSON object containing keys: "
    "action_type ('move_entry'|'find_slot'|'optimize_strategy'|'explain_conflict'|'clarify'), "
    "summary (string), reasoning (string), course_hint (string|null), "
    "target_day (string|null), target_time_window ('morning'|'afternoon'|'HH:MM'|null), "
    "target_room_hint (string|null), recommended_strategy ('balanced'|'compact_students'|'preference_first'|null)."
)


def _extract_json_block(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned)


class FallbackRuleAdapter(AIProviderAdapter):
    """Deterministic offline rule-based interpreter.

    Explicitly labeled as DEMO / FALLBACK mode so users always know no real LLM
    API was called.
    """

    provider_name = "fallback"
    is_fallback = True

    def interpret(self, prompt: str, context_summary: dict[str, Any]) -> AIActionPayload:
        text = prompt.strip()
        lower = text.lower()
        courses: list[dict[str, Any]] = context_summary.get("courses", [])
        rooms: list[dict[str, Any]] = context_summary.get("classrooms", [])

        # Match course by code or title keywords
        matched_course = None
        for c in courses:
            if c["course_code"].lower() in lower:
                matched_course = c
                break
        if not matched_course:
            best_score = 0
            for c in courses:
                words = [w for w in re.split(r"[^a-z0-9]+", c["title"].lower()) if len(w) >= 3]
                score = sum(1 for w in words if w in lower)
                # Boost lab match when user explicitly writes "lab"
                if "lab" in lower and c.get("is_lab"):
                    score += 2
                elif "lab" not in lower and not c.get("is_lab") and score > 0:
                    score += 1
                if score > best_score:
                    best_score = score
                    matched_course = c

        # Match day
        matched_day = next((d for d in DAYS if d.lower() in lower), None)

        # Match explicit time HH:MM or morning/afternoon
        time_match = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", lower)
        time_window = None
        if time_match:
            time_window = f"{int(time_match.group(1)):02d}:{time_match.group(2)}"
        elif "morning" in lower:
            time_window = "morning"
        elif "afternoon" in lower or "evening" in lower:
            time_window = "afternoon"

        # Match classroom
        matched_room = None
        for r in rooms:
            if r["room_number"].lower() in lower:
                matched_room = r["room_number"]
                break

        # Detect intent
        if any(k in lower for k in ("conflict", "alternative", "fix", "resolve", "clash", "overlap")):
            return AIActionPayload(
                action_type="explain_conflict",
                summary="Analyze current conflicts and suggest valid alternative placements.",
                reasoning="Offline keyword match detected a conflict-resolution request.",
                provider_label="Offline Demo / Rule-Based Fallback (No LLM API Configured)",
                is_fallback=True,
                confidence="medium",
                course_hint=matched_course["course_code"] if matched_course else None,
            )

        if any(k in lower for k in ("gap", "better", "optim", "compact", "prefer", "balance", "improve")):
            strategy = "balanced"
            if any(k in lower for k in ("gap", "compact", "wait")):
                strategy = "compact_students"
            elif any(k in lower for k in ("prefer", "instructor")):
                strategy = "preference_first"
            return AIActionPayload(
                action_type="optimize_strategy",
                summary=f"Regenerate timetable using the '{strategy}' optimization strategy.",
                reasoning="Offline keyword match detected a schedule quality optimization request.",
                provider_label="Offline Demo / Rule-Based Fallback (No LLM API Configured)",
                is_fallback=True,
                confidence="high",
                recommended_strategy=strategy,
            )

        if any(k in lower for k in ("find", "available slot", "free slot", "when can", "suggest a slot")):
            if not matched_course:
                return AIActionPayload(
                    action_type="clarify",
                    summary="Please specify which course you want to find a slot for.",
                    reasoning="Could not match any course code or title keyword in the prompt.",
                    provider_label="Offline Demo / Rule-Based Fallback (No LLM API Configured)",
                    is_fallback=True,
                    confidence="low",
                )
            return AIActionPayload(
                action_type="find_slot",
                summary=f"Find valid conflict-free slots for {matched_course['course_code']} ({matched_course['title']}).",
                reasoning="Offline rule-based parser matched course and slot-search keywords.",
                provider_label="Offline Demo / Rule-Based Fallback (No LLM API Configured)",
                is_fallback=True,
                confidence="high",
                course_hint=matched_course["course_code"],
                target_day=matched_day,
                target_time_window=time_window,
            )

        if any(k in lower for k in ("move", "reschedule", "shift", "change", "put", "assign")):
            if not matched_course:
                return AIActionPayload(
                    action_type="clarify",
                    summary="I detected a move request, but could not identify the course. Please include the course code or title.",
                    reasoning="No known course code or keyword matched the request.",
                    provider_label="Offline Demo / Rule-Based Fallback (No LLM API Configured)",
                    is_fallback=True,
                    confidence="low",
                )
            return AIActionPayload(
                action_type="move_entry",
                summary=(
                    f"Propose moving {matched_course['course_code']}"
                    + (f" to {matched_day}" if matched_day else "")
                    + (f" ({time_window})" if time_window else "")
                    + (f" in {matched_room}" if matched_room else "")
                    + "."
                ),
                reasoning="Offline rule-based parser extracted target course/day/time/room hints.",
                provider_label="Offline Demo / Rule-Based Fallback (No LLM API Configured)",
                is_fallback=True,
                confidence="medium",
                course_hint=matched_course["course_code"],
                target_day=matched_day,
                target_time_window=time_window,
                target_room_hint=matched_room,
            )

        return AIActionPayload(
            action_type="clarify",
            summary="Could not map request to a supported scheduling action.",
            reasoning=(
                "Try prompts like: 'Move SE201 to Tuesday morning', "
                "'Find an available slot for the database lab', "
                "'Suggest a better timetable with fewer gaps', or "
                "'Show possible alternatives for this scheduling conflict'."
            ),
            provider_label="Offline Demo / Rule-Based Fallback (No LLM API Configured)",
            is_fallback=True,
            confidence="low",
        )


class OpenAIAdapter(AIProviderAdapter):
    """OpenAI-compatible REST chat completions adapter."""

    provider_name = "openai"
    is_fallback = False

    def __init__(self, api_key: str, model: str, base_url: str, timeout: float = 20.0) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def interpret(self, prompt: str, context_summary: dict[str, Any]) -> AIActionPayload:
        payload = {
            "model": self.model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": json.dumps({"request": prompt, "context": context_summary}),
                },
            ],
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
        content = data["choices"][0]["message"]["content"]
        parsed = _extract_json_block(content)
        return AIActionPayload(
            action_type=parsed.get("action_type", "clarify"),
            summary=parsed.get("summary", "AI-proposed scheduling action"),
            reasoning=parsed.get("reasoning", ""),
            provider_label=f"OpenAI API ({self.model})",
            is_fallback=False,
            confidence="high",
            course_hint=parsed.get("course_hint"),
            target_day=parsed.get("target_day"),
            target_time_window=parsed.get("target_time_window"),
            target_room_hint=parsed.get("target_room_hint"),
            recommended_strategy=parsed.get("recommended_strategy"),
        )


class GeminiAdapter(AIProviderAdapter):
    """Google Gemini REST API adapter."""

    provider_name = "gemini"
    is_fallback = False

    def __init__(self, api_key: str, model: str, timeout: float = 20.0) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def interpret(self, prompt: str, context_summary: dict[str, Any]) -> AIActionPayload:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        body = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": f"{SYSTEM_PROMPT}\n\nRequest: {prompt}\nContext: {json.dumps(context_summary)}"
                        }
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, params={"key": self.api_key}, json=body)
            resp.raise_for_status()
            data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = _extract_json_block(text)
        return AIActionPayload(
            action_type=parsed.get("action_type", "clarify"),
            summary=parsed.get("summary", "AI-proposed scheduling action"),
            reasoning=parsed.get("reasoning", ""),
            provider_label=f"Google Gemini API ({self.model})",
            is_fallback=False,
            confidence="high",
            course_hint=parsed.get("course_hint"),
            target_day=parsed.get("target_day"),
            target_time_window=parsed.get("target_time_window"),
            target_room_hint=parsed.get("target_room_hint"),
            recommended_strategy=parsed.get("recommended_strategy"),
        )


class AIProviderFactory:
    """Selects real LLM adapter when configured, otherwise honest Fallback mode."""

    @staticmethod
    def create(settings: Settings) -> AIProviderAdapter:
        provider = (settings.ai_provider or "fallback").strip().lower()
        if provider == "openai" and settings.openai_api_key.strip():
            return OpenAIAdapter(
                api_key=settings.openai_api_key.strip(),
                model=settings.openai_model,
                base_url=settings.openai_base_url,
                timeout=settings.ai_timeout_seconds,
            )
        if provider == "gemini" and settings.gemini_api_key.strip():
            return GeminiAdapter(
                api_key=settings.gemini_api_key.strip(),
                model=settings.gemini_model,
                timeout=settings.ai_timeout_seconds,
            )
        if provider in ("openai", "gemini"):
            logger.warning(
                "AI_PROVIDER=%s requested but API key missing; falling back to offline rule-based demo mode.",
                provider,
            )
        return FallbackRuleAdapter()

    @staticmethod
    def get_status(settings: Settings) -> dict[str, Any]:
        adapter = AIProviderFactory.create(settings)
        return {
            "configured_provider": settings.ai_provider,
            "active_provider": adapter.provider_name,
            "is_fallback": adapter.is_fallback,
            "mode_label": (
                "Demo / Fallback Mode (Offline Rule-Based)"
                if adapter.is_fallback
                else f"Live AI Provider ({adapter.provider_name})"
            ),
            "openai_key_present": bool(settings.openai_api_key.strip()),
            "gemini_key_present": bool(settings.gemini_api_key.strip()),
        }
