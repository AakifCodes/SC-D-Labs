"""Export service generating CSV and styled PDF timetable reports (FR09)."""
from __future__ import annotations

import csv
import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.constants import WEEKDAY_ORDER
from app.models.timetable_version import TimetableVersion


class ExportService:
    """Exports persisted timetable versions to CSV and landscape PDF."""

    @staticmethod
    def _sorted_entries(version: TimetableVersion) -> list:
        return sorted(
            version.entries,
            key=lambda e: (WEEKDAY_ORDER.get(e.day, 99), e.start_time, e.section.code if e.section else ""),
        )

    def export_csv(self, version: TimetableVersion) -> str:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Day",
            "Start Time",
            "End Time",
            "Course Code",
            "Course Title",
            "Type",
            "Instructor",
            "Classroom",
            "Room Type",
            "Section",
            "Students",
            "Manual Override",
            "Notes",
        ])
        for entry in self._sorted_entries(version):
            writer.writerow([
                entry.day,
                entry.start_time,
                entry.end_time,
                entry.course.course_code if entry.course else "",
                entry.course.title if entry.course else "",
                "Laboratory" if (entry.course and entry.course.is_lab) else "Lecture",
                entry.instructor.name if entry.instructor else "",
                entry.classroom.room_number if entry.classroom else "",
                entry.classroom.room_type if entry.classroom else "",
                entry.section.code if entry.section else "",
                entry.section.student_count if entry.section else "",
                "Yes" if entry.is_manual_override else "No",
                entry.notes or "",
            ])
        return output.getvalue()

    def export_pdf(
        self,
        version: TimetableVersion,
        institution_name: str = "Smart University",
        academic_term: str = "Fall 2026",
    ) -> bytes:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(A4),
            rightMargin=0.45 * inch,
            leftMargin=0.45 * inch,
            topMargin=0.45 * inch,
            bottomMargin=0.45 * inch,
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "TTTitle",
            parent=styles["Heading1"],
            fontSize=16,
            textColor=colors.HexColor("#312E81"),
            spaceAfter=4,
        )
        sub_style = ParagraphStyle(
            "TTSub",
            parent=styles["Normal"],
            fontSize=9,
            textColor=colors.HexColor("#475569"),
            spaceAfter=10,
        )

        elements = [
            Paragraph(f"{institution_name} — Weekly Timetable", title_style),
            Paragraph(
                f"Version: <b>{version.name}</b> &nbsp;|&nbsp; Term: {academic_term} &nbsp;|&nbsp; "
                f"Status: <b>{version.status.upper()}</b> &nbsp;|&nbsp; "
                f"Approved: {'Yes' if version.is_approved else 'No'} &nbsp;|&nbsp; "
                f"Conflicts: {version.conflict_count} &nbsp;|&nbsp; "
                f"Quality Score: {version.quality_score:.1f}/100 &nbsp;|&nbsp; "
                f"Exported: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                sub_style,
            ),
            Spacer(1, 6),
        ]

        data = [[
            "Day", "Time", "Course", "Type", "Instructor", "Room", "Section", "Students"
        ]]
        for entry in self._sorted_entries(version):
            c_label = f"{entry.course.course_code} — {entry.course.title}" if entry.course else ""
            data.append([
                entry.day,
                f"{entry.start_time}–{entry.end_time}",
                c_label[:42],
                "Lab" if (entry.course and entry.course.is_lab) else "Lecture",
                entry.instructor.name if entry.instructor else "",
                entry.classroom.room_number if entry.classroom else "",
                entry.section.code if entry.section else "",
                str(entry.section.student_count) if entry.section else "",
            ])

        table = Table(
            data,
            colWidths=[
                0.9 * inch, 1.05 * inch, 2.9 * inch, 0.7 * inch,
                1.65 * inch, 0.9 * inch, 0.85 * inch, 0.75 * inch,
            ],
            repeatRows=1,
        )
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#3730A3")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9),
            ("FONTSIZE", (0, 1), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
            ("TOPPADDING", (0, 0), (-1, 0), 7),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        elements.append(table)
        doc.build(elements)
        return buffer.getvalue()
