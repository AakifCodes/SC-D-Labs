"""TimetableVersion ORM model."""
from __future__ import annotations

from datetime import UTC, datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import DEFAULT_STRATEGY, STATUS_DRAFT
from app.database.base import Base


class TimetableVersion(Base):
    __tablename__ = "timetable_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default=STATUS_DRAFT, index=True)
    strategy: Mapped[str] = mapped_column(String(40), nullable=False, default=DEFAULT_STRATEGY)
    solver_status: Mapped[str] = mapped_column(String(30), nullable=False, default="UNKNOWN")
    solve_time_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    quality_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    baseline_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    conflict_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    is_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    entries = relationship(
        "TimetableEntry",
        back_populates="version",
        cascade="all, delete-orphan",
    )
