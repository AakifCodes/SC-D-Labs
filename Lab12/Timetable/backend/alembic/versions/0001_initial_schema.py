"""Initial relational schema for Smart University Timetable Generator.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-28
"""
from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "student_sections",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(30), nullable=False, unique=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("department", sa.String(100), nullable=False, server_default="General"),
        sa.Column("semester", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("student_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("student_count > 0", name="ck_section_student_count_positive"),
    )
    op.create_index("ix_student_sections_code", "student_sections", ["code"])

    op.create_table(
        "instructors",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("employee_code", sa.String(30), nullable=False, unique=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(150), nullable=True, unique=True),
        sa.Column("department", sa.String(100), nullable=False, server_default="General"),
        sa.Column("max_daily_hours", sa.Integer(), nullable=False, server_default="6"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_instructors_employee_code", "instructors", ["employee_code"])

    op.create_table(
        "classrooms",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("room_number", sa.String(40), nullable=False, unique=True),
        sa.Column("building", sa.String(100), nullable=False, server_default="Main Block"),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.Column("room_type", sa.String(30), nullable=False),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("capacity > 0", name="ck_classroom_capacity_positive"),
    )
    op.create_index("ix_classrooms_room_number", "classrooms", ["room_number"])
    op.create_index("ix_classrooms_room_type", "classrooms", ["room_type"])

    op.create_table(
        "time_slots",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("day", sa.String(20), nullable=False),
        sa.Column("start_time", sa.String(5), nullable=False),
        sa.Column("end_time", sa.String(5), nullable=False),
        sa.Column("label", sa.String(60), nullable=False, server_default="Slot"),
        sa.Column("is_break", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("slot_order", sa.Integer(), nullable=False, server_default="1"),
        sa.UniqueConstraint("day", "start_time", "end_time", name="uq_time_slot_interval"),
    )
    op.create_index("ix_time_slots_day", "time_slots", ["day"])

    op.create_table(
        "courses",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("course_code", sa.String(30), nullable=False, unique=True),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("credit_hours", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("weekly_sessions", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("session_duration_minutes", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("is_lab", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("required_room_type", sa.String(30), nullable=False, server_default="Lecture Room"),
        sa.Column("instructor_id", sa.Integer(), sa.ForeignKey("instructors.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("section_id", sa.Integer(), sa.ForeignKey("student_sections.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("credit_hours >= 1", name="ck_course_credit_hours_positive"),
        sa.CheckConstraint("weekly_sessions >= 1", name="ck_course_weekly_sessions_positive"),
        sa.CheckConstraint("session_duration_minutes >= 15", name="ck_course_duration_min"),
    )
    op.create_index("ix_courses_course_code", "courses", ["course_code"])
    op.create_index("ix_courses_instructor_id", "courses", ["instructor_id"])
    op.create_index("ix_courses_section_id", "courses", ["section_id"])

    op.create_table(
        "instructor_availability",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("instructor_id", sa.Integer(), sa.ForeignKey("instructors.id", ondelete="CASCADE"), nullable=False),
        sa.Column("time_slot_id", sa.Integer(), sa.ForeignKey("time_slots.id", ondelete="CASCADE"), nullable=False),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_preferred", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.UniqueConstraint("instructor_id", "time_slot_id", name="uq_instructor_slot_availability"),
    )
    op.create_index("ix_instructor_availability_instructor_id", "instructor_availability", ["instructor_id"])
    op.create_index("ix_instructor_availability_time_slot_id", "instructor_availability", ["time_slot_id"])

    op.create_table(
        "timetable_versions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
        sa.Column("strategy", sa.String(40), nullable=False, server_default="balanced"),
        sa.Column("solver_status", sa.String(30), nullable=False, server_default="UNKNOWN"),
        sa.Column("solve_time_ms", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("quality_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("baseline_score", sa.Float(), nullable=True),
        sa.Column("conflict_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_approved", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_timetable_versions_status", "timetable_versions", ["status"])
    op.create_index("ix_timetable_versions_is_active", "timetable_versions", ["is_active"])

    op.create_table(
        "timetable_entries",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("version_id", sa.Integer(), sa.ForeignKey("timetable_versions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("instructor_id", sa.Integer(), sa.ForeignKey("instructors.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("classroom_id", sa.Integer(), sa.ForeignKey("classrooms.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("section_id", sa.Integer(), sa.ForeignKey("student_sections.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("session_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("day", sa.String(20), nullable=False),
        sa.Column("start_time", sa.String(5), nullable=False),
        sa.Column("end_time", sa.String(5), nullable=False),
        sa.Column("is_manual_override", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("notes", sa.String(255), nullable=True),
    )
    op.create_index("ix_entry_version_day_start", "timetable_entries", ["version_id", "day", "start_time"])
    op.create_index("ix_timetable_entries_version_id", "timetable_entries", ["version_id"])

    op.create_table(
        "application_settings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("key", sa.String(80), nullable=False, unique=True),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("description", sa.String(255), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_application_settings_key", "application_settings", ["key"])

    op.create_table(
        "activity_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("message", sa.String(300), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False, server_default="info"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_activity_logs_created_at", "activity_logs", ["created_at"])


def downgrade() -> None:
    op.drop_table("activity_logs")
    op.drop_table("application_settings")
    op.drop_table("timetable_entries")
    op.drop_table("timetable_versions")
    op.drop_table("instructor_availability")
    op.drop_table("courses")
    op.drop_table("time_slots")
    op.drop_table("classrooms")
    op.drop_table("instructors")
    op.drop_table("student_sections")
