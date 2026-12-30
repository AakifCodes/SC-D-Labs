# AI-Assisted Feature & Critical Evaluation — LO6

## 1. Overview

The **AI Timetable Assistant** (`backend/app/ai/`, `frontend/src/pages/AIAssistant.jsx`) allows academic administrators to submit natural language scheduling requests such as:

- *"Move SE201 to Tuesday morning"*
- *"Find an available slot for the database lab"*
- *"Suggest a better timetable with fewer gaps"*
- *"Show possible alternatives for this scheduling conflict"*

## 2. Provider Architecture (Adapter + Factory Pattern)

All AI interactions flow through the abstract `AIProviderAdapter` interface (`backend/app/ai/base.py`):

| Adapter | Trigger | Description |
|---|---|---|
| **`OpenAIAdapter`** | `AI_PROVIDER=openai` + `OPENAI_API_KEY` | OpenAI-compatible Chat Completions REST API requesting strict JSON output |
| **`GeminiAdapter`** | `AI_PROVIDER=gemini` + `GEMINI_API_KEY` | Google Gemini `generateContent` REST API with `responseMimeType: application/json` |
| **`FallbackRuleAdapter`** | Default / no API key / API error | Deterministic offline rule-based parser — **explicitly labeled as Demo/Fallback Mode** |

No API keys are hardcoded; configuration lives exclusively in `.env` (see `.env.example`).

## 3. Structured Output Format

Every adapter produces an `AIActionPayload` containing:

- `action_type`: `move_entry` | `find_slot` | `optimize_strategy` | `explain_conflict` | `clarify`
- `summary` and `reasoning`
- `provider_label` and `is_fallback` (truthfully distinguishes live LLM vs. fallback)
- `course_hint`, `target_day`, `target_time_window`, `target_room_hint`, `recommended_strategy`

## 4. Safety, Independent Validation & User Confirmation

1. **AI never writes directly to SQLite** and never bypasses `CPSATScheduler` or `ConstraintValidator`.
2. After interpretation, `AITimetableAssistant` checks that referenced entities exist and runs `ConstraintValidator.validate_proposed_edit(...)` against all six hard constraints (C1–C6) and partial time-interval overlaps.
3. Only conflict-free proposals are marked `can_apply = True`.
4. Proposals are stored temporarily in memory until the user explicitly clicks **Confirm & Apply Change** or **Reject Proposal**.
5. Upon confirmation, `TimetableService.update_entry()` re-validates the edit before committing and records an audit event via `EventBus`.

## 5. Critical Evaluation & Limitations

### Strengths
- Lowers friction for non-technical administrators requesting schedule tweaks or conflict explanations.
- Strict human-in-the-loop workflow eliminates silent corruption or constraint violations.
- Works completely offline via a transparently labeled fallback adapter.

### Limitations
- **Hallucination / Ambiguity Risk**: Real LLMs may misinterpret informal course names or emit invalid time strings—mitigated by strict entity lookup and independent backend validation.
- **Fallback Mode Limits**: Rule-based keyword matching cannot handle complex multi-step constraints like *"swap Dr. Khan's Wednesday lecture with Prof. Ahmed's afternoon session except before 10:00"*.
- **No Multi-Turn Memory**: Each prompt is interpreted independently against the current active timetable snapshot.
- **External API Dependencies**: Live LLM providers require valid credentials, network access, and may incur latency or cost.
- **Unconfirmed Proposal Storage**: Pending proposals are held in process memory (`_PENDING_PROPOSALS`) and expire on server restart.
