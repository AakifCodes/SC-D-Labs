"""Domain and application exception hierarchy."""
from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base application exception."""

    def __init__(self, message: str, status_code: int = 400, details: Any = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details


class NotFoundError(AppError):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str, identifier: Any) -> None:
        super().__init__(f"{resource} with ID/key '{identifier}' was not found.", status_code=404)


class DuplicateEntityError(AppError):
    """Raised when a unique constraint would be violated."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=409)


class ValidationConflictError(AppError):
    """Raised when an operation violates scheduling constraints."""

    def __init__(self, message: str, conflicts: list[dict[str, Any]] | None = None) -> None:
        super().__init__(message, status_code=409, details={"conflicts": conflicts or []})


class ReferentialIntegrityError(AppError):
    """Raised when deleting a record still referenced by other entities."""

    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=409)


class InfeasibleScheduleError(AppError):
    """Raised when the scheduler cannot produce a valid timetable."""

    def __init__(self, message: str, diagnostics: list[str] | None = None) -> None:
        super().__init__(message, status_code=422, details={"diagnostics": diagnostics or []})
