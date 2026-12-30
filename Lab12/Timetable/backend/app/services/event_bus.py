"""Observer Pattern EventBus decoupling business services from activity logging."""
from __future__ import annotations

from typing import Protocol

from sqlalchemy.orm import Session

from app.models.activity_log import ActivityLog


class DomainEventObserver(Protocol):
    def on_event(self, event_type: str, message: str, severity: str = "info") -> None:
        ...


class ActivityLogObserver:
    """Persists domain events into the activity_logs SQLite table."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def on_event(self, event_type: str, message: str, severity: str = "info") -> None:
        self.db.add(ActivityLog(event_type=event_type, message=message[:300], severity=severity))
        self.db.flush()


class EventBus:
    """Lightweight synchronous observer hub."""

    def __init__(self) -> None:
        self._observers: list[DomainEventObserver] = []

    def subscribe(self, observer: DomainEventObserver) -> None:
        self._observers.append(observer)

    def publish(self, event_type: str, message: str, severity: str = "info") -> None:
        for observer in self._observers:
            observer.on_event(event_type, message, severity)


def build_event_bus(db: Session) -> EventBus:
    bus = EventBus()
    bus.subscribe(ActivityLogObserver(db))
    return bus
