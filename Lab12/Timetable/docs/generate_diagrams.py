"""Generate crisp, publication-grade PNG diagrams for the docs/ folder.

Uses Pillow so diagrams render offline with consistent typography and styling.
Matches the editable PlantUML sources (.puml) and the implemented codebase.
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent

# Color palette (clean modern slate + indigo academic theme)
BG = "#F8FAFC"
CARD = "#FFFFFF"
BORDER = "#CBD5E1"
PRIMARY = "#3730A3"
PRIMARY_LIGHT = "#EEF2FF"
PRIMARY_BORDER = "#818CF8"
TEXT = "#0F172A"
MUTED = "#475569"
SUCCESS_BG = "#ECFDF5"
SUCCESS_BORDER = "#10B981"
WARN_BG = "#FFFBEB"
WARN_BORDER = "#F59E0B"
ERR_BG = "#FEF2F2"
ERR_BORDER = "#EF4444"
TEAL_BG = "#F0FDFA"
TEAL_BORDER = "#14B8A6"
LINE = "#334155"


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def draw_arrow(draw: ImageDraw.ImageDraw, x1: float, y1: float, x2: float, y2: float,
               color: str = LINE, width: int = 2, dashed: bool = False,
               head: str = "triangle", hollow: bool = False) -> None:
    import math
    if dashed:
        dist = math.hypot(x2 - x1, y2 - y1)
        if dist > 0:
            steps = max(1, int(dist // 12))
            for i in range(0, steps, 2):
                sx = x1 + (x2 - x1) * (i / steps)
                sy = y1 + (y2 - y1) * (i / steps)
                ex = x1 + (x2 - x1) * (min(i + 1, steps) / steps)
                ey = y1 + (y2 - y1) * (min(i + 1, steps) / steps)
                draw.line((sx, sy, ex, ey), fill=color, width=width)
    else:
        draw.line((x1, y1, x2, y2), fill=color, width=width)

    if head == "none":
        return
    angle = math.atan2(y2 - y1, x2 - x1)
    size = 12
    left = (x2 - size * math.cos(angle - math.pi / 6), y2 - size * math.sin(angle - math.pi / 6))
    right = (x2 - size * math.cos(angle + math.pi / 6), y2 - size * math.sin(angle + math.pi / 6))
    if head == "triangle":
        fill = BG if hollow else color
        draw.polygon([(x2, y2), left, right], fill=fill, outline=color)
    elif head == "vee":
        draw.line((x2, y2, left[0], left[1]), fill=color, width=width)
        draw.line((x2, y2, right[0], right[1]), fill=color, width=width)


def draw_centered_text(draw: ImageDraw.ImageDraw, box: tuple[float, float, float, float],
                       text: str, font, fill: str = TEXT, line_gap: int = 4) -> None:
    x1, y1, x2, y2 = box
    lines = text.split("\n")
    heights = []
    widths = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        widths.append(bbox[2] - bbox[0])
        heights.append(bbox[3] - bbox[1])
    total_h = sum(heights) + line_gap * (len(lines) - 1)
    cy = y1 + (y2 - y1 - total_h) / 2
    for line, w, h in zip(lines, widths, heights):
        cx = x1 + (x2 - x1 - w) / 2
        draw.text((cx, cy), line, font=font, fill=fill)
        cy += h + line_gap


def draw_actor(draw: ImageDraw.ImageDraw, cx: int, cy: int, label: str, font) -> None:
    r = 18
    # Head
    draw.ellipse((cx - r, cy - 55 - r, cx + r, cy - 55 + r), fill=PRIMARY_LIGHT, outline=PRIMARY, width=3)
    # Body
    draw.line((cx, cy - 37, cx, cy + 12), fill=PRIMARY, width=3)
    # Arms
    draw.line((cx - 30, cy - 18, cx + 30, cy - 18), fill=PRIMARY, width=3)
    # Legs
    draw.line((cx, cy + 12, cx - 24, cy + 48), fill=PRIMARY, width=3)
    draw.line((cx, cy + 12, cx + 24, cy + 48), fill=PRIMARY, width=3)
    draw_centered_text(draw, (cx - 110, cy + 56, cx + 110, cy + 112), label, font, TEXT, 2)


def draw_header(draw: ImageDraw.ImageDraw, width: int, title: str, subtitle: str) -> None:
    f_title = load_font(30, bold=True)
    f_sub = load_font(16, bold=False)
    draw.rectangle((0, 0, width, 92), fill=PRIMARY)
    draw.text((40, 18), title, font=f_title, fill="#FFFFFF")
    draw.text((40, 58), subtitle, font=f_sub, fill="#E0E7FF")


def make_use_case_diagram() -> None:
    W, H = 1900, 1180
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    f_bold = load_font(16, bold=True)
    f_reg = load_font(15, bold=False)
    f_sm = load_font(13, bold=False)

    draw_header(d, W, "UML Use Case Diagram",
                "Smart University Timetable Generator — Actors, System Boundary, Use Cases & <<include>> Relationships")

    # System boundary
    bx1, by1, bx2, by2 = 340, 128, 1540, 1130
    d.rounded_rectangle((bx1, by1, bx2, by2), radius=16, fill="#FFFFFF", outline=PRIMARY, width=3)
    d.text((bx1 + 26, by1 + 16), "System Boundary: Smart University Timetable Generator", font=f_bold, fill=PRIMARY)

    # Actors
    draw_actor(d, 165, 480, "Academic Administrator\n/ Scheduler", f_bold)
    draw_actor(d, 1730, 390, "Department Head\n/ Reviewer", f_bold)
    draw_actor(d, 1730, 810, "AI Provider\n(LLM API / Fallback)", f_bold)

    left_ucs = [
        ("UC01: Manage Courses", 220),
        ("UC02: Manage Instructors & Availability", 322),
        ("UC03: Manage Classrooms", 424),
        ("UC04: Manage Student Sections", 526),
        ("UC05: Configure Days & Time Slots", 628),
        ("UC06: Generate Timetable (OR-Tools CP-SAT)", 730),
        ("UC08: Manually Edit Timetable Entry", 832),
        ("UC10: Save, Approve & Restore Versions", 934),
        ("UC13: Load Demo Scenarios / Reset Data", 1036),
    ]
    right_ucs = [
        ("UC07: View Weekly / Filtered Timetables", 310),
        ("UC11: Export Timetable (CSV / PDF)", 470),
        ("UC09: Validate Timetable &\nConflict Report", 660),
        ("UC12: Use AI Timetable Assistant", 860),
    ]

    uc_centers = {}
    for label, cy in left_ucs:
        x1, y1, x2, y2 = 400, cy - 38, 860, cy + 38
        fill = PRIMARY_LIGHT if ("UC06" in label or "UC08" in label) else "#F8FAFC"
        border = PRIMARY_BORDER if ("UC06" in label or "UC08" in label) else "#64748B"
        d.ellipse((x1, y1, x2, y2), fill=fill, outline=border, width=2)
        draw_centered_text(d, (x1 + 16, y1, x2 - 16, y2), label, f_reg, TEXT)
        uc_centers[label[:4]] = ((x1, cy), (x2, cy))
        # Connect Admin
        d.line((202, 465, x1, cy), fill="#475569", width=2)

    for label, cy in right_ucs:
        x1, y1, x2, y2 = 1040, cy - 42, 1480, cy + 42
        is_val = "UC09" in label
        fill = SUCCESS_BG if is_val else (WARN_BG if "UC12" in label else "#F8FAFC")
        border = SUCCESS_BORDER if is_val else (WARN_BORDER if "UC12" in label else "#64748B")
        d.ellipse((x1, y1, x2, y2), fill=fill, outline=border, width=2)
        draw_centered_text(d, (x1 + 16, y1, x2 - 16, y2), label, f_reg, TEXT)
        uc_centers[label[:4]] = ((x1, cy), (x2, cy))

    # Connect Admin to UC07, UC09, UC11, UC12 via soft elbow lines
    for code in ["UC07", "UC11", "UC12"]:
        lx, ly = uc_centers[code][0]
        d.line((202, 465, lx - 140, ly), fill="#94A3B8", width=1)
        d.line((lx - 140, ly, lx, ly), fill="#94A3B8", width=1)

    # Connect Reviewer to UC07, UC09, UC11
    for code in ["UC07", "UC09", "UC11"]:
        rx, ry = uc_centers[code][1]
        d.line((rx, ry, 1695, 380), fill="#475569", width=2)

    # Connect AI Provider to UC12
    rx, ry = uc_centers["UC12"][1]
    d.line((rx, ry, 1695, 795), fill=WARN_BORDER, width=2)

    # <<include>> arrows to UC09
    vx, vy = uc_centers["UC09"][0]
    for code, offset in [("UC06", -18), ("UC08", 0), ("UC10", 18)]:
        sx, sy = uc_centers[code][1]
        draw_arrow(d, sx, sy, vx, vy + offset, color=SUCCESS_BORDER, width=2, dashed=True, head="vee")
        mx, my = (sx + vx) / 2, (sy + vy + offset) / 2
        d.rectangle((mx - 42, my - 11, mx + 42, my + 11), fill="#FFFFFF")
        draw_centered_text(d, (mx - 42, my - 11, mx + 42, my + 11), "<<include>>", f_sm, "#047857")

    # UC12 includes UC09
    draw_arrow(d, 1260, 818, 1260, 702, color=SUCCESS_BORDER, width=2, dashed=True, head="vee")
    d.rectangle((1216, 748, 1304, 770), fill="#FFFFFF")
    draw_centered_text(d, (1216, 748, 1304, 770), "<<include>>", f_sm, "#047857")

    # Legend
    d.rounded_rectangle((36, 1020, 310, 1130), radius=8, fill="#FFFFFF", outline=BORDER, width=2)
    d.text((52, 1032), "Legend", font=f_bold, fill=TEXT)
    d.line((52, 1066, 106, 1066), fill="#475569", width=2)
    d.text((118, 1057), "Association", font=f_sm, fill=MUTED)
    draw_arrow(d, 52, 1094, 106, 1094, color=SUCCESS_BORDER, width=2, dashed=True, head="vee")
    d.text((118, 1085), "<<include>> validation", font=f_sm, fill=MUTED)

    img.save(OUT_DIR / "use_case_diagram.png", "PNG")


def draw_uml_class(d: ImageDraw.ImageDraw, x: int, y: int, w: int, title: str,
                   attrs: list[str], methods: list[str],
                   header_bg: str = PRIMARY, body_bg: str = "#FFFFFF",
                   stereotype: str | None = None) -> tuple[int, int, int, int]:
    f_stereo = load_font(12, bold=False)
    f_title = load_font(15, bold=True)
    f_body = load_font(13, bold=False)

    hh = 50 if stereotype else 34
    ah = max(18, len(attrs) * 19 + 14) if attrs else 12
    mh = max(18, len(methods) * 19 + 14) if methods else 12
    total_h = hh + ah + mh

    d.rounded_rectangle((x, y, x + w, y + total_h), radius=6, fill=body_bg, outline=header_bg, width=2)
    d.rectangle((x, y, x + w, y + hh), fill=header_bg)
    if stereotype:
        draw_centered_text(d, (x, y + 4, x + w, y + 22), f"<<{stereotype}>>", f_stereo, "#E0E7FF")
        draw_centered_text(d, (x, y + 22, x + w, y + hh), title, f_title, "#FFFFFF")
    else:
        draw_centered_text(d, (x, y, x + w, y + hh), title, f_title, "#FFFFFF")

    cy = y + hh + 6
    for a in attrs:
        d.text((x + 10, cy), a, font=f_body, fill=TEXT)
        cy += 19
    d.line((x, y + hh + ah, x + w, y + hh + ah), fill=BORDER, width=1)
    cy = y + hh + ah + 6
    for m in methods:
        d.text((x + 10, cy), m, font=f_body, fill=MUTED)
        cy += 19
    return (x, y, x + w, y + total_h)


def make_class_diagram() -> None:
    W, H = 2200, 1460
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    f_pkg = load_font(15, bold=True)

    draw_header(d, W, "UML Class Diagram (Aligned with Implemented Backend)",
                "Domain Entities, OR-Tools CP-SAT Scheduler (Strategy + Factory), Validation Engine (OCP), AI Assistant (Adapter), Services")

    # Package backgrounds
    packages = [
        (30, 120, 740, 1420, "Domain Layer (backend/app/domain)", "#F1F5F9"),
        (770, 120, 1460, 740, "Scheduling Engine (Strategy & Factory Patterns)", "#EEF2FF"),
        (1490, 120, 2170, 740, "Validation Engine (OCP & Composite Rule Pattern)", "#ECFDF5"),
        (770, 770, 1460, 1420, "AI Assistant (Adapter & Factory Patterns)", "#FFFBEB"),
        (1490, 770, 2170, 1420, "Application Services & Observer Bus", "#F0FDFA"),
    ]
    for x1, y1, x2, y2, name, bg in packages:
        d.rounded_rectangle((x1, y1, x2, y2), radius=12, fill=bg, outline=BORDER, width=2)
        d.text((x1 + 16, y1 + 12), name, font=f_pkg, fill=TEXT)

    # Domain Layer
    draw_uml_class(d, 55, 165, 310, "CourseDomain", [
        "+ id: int", "+ course_code: str", "+ weekly_sessions: int",
        "+ session_duration_minutes: int", "+ is_lab: bool",
        "+ required_room_type: str", "+ instructor_id: int", "+ section_id: int",
    ], [], "#334155")

    draw_uml_class(d, 395, 165, 320, "InstructorDomain", [
        "+ id: int", "+ employee_code: str", "+ name: str",
        "+ unavailable_slot_ids: set[int]", "+ preferred_slot_ids: set[int]",
    ], ["+ is_available(slot_id): bool", "+ is_preferred(slot_id): bool"], "#334155")

    draw_uml_class(d, 55, 425, 310, "ClassroomDomain", [
        "+ id: int", "+ room_number: str", "+ capacity: int",
        "+ room_type: str", "+ is_available: bool",
    ], ["+ supports_lab(): bool"], "#334155")

    draw_uml_class(d, 395, 425, 320, "StudentSectionDomain", [
        "+ id: int", "+ code: str", "+ name: str", "+ student_count: int",
    ], [], "#334155")

    draw_uml_class(d, 55, 645, 660, "TimeSlotDomain", [
        "+ id: int", "+ day: str", "+ start_time: str", "+ end_time: str", "+ is_break: bool",
    ], ["+ start_minutes(): int", "+ end_minutes(): int", "+ overlaps(other: TimeSlotDomain): bool"], "#334155")

    draw_uml_class(d, 55, 895, 660, "TimetableEntryDomain", [
        "+ id: int | None", "+ course_id: int", "+ instructor_id: int",
        "+ classroom_id: int", "+ section_id: int", "+ session_number: int",
        "+ day: str", "+ start_time: str", "+ end_time: str",
    ], ["+ overlaps(other: TimetableEntryDomain): bool", "+ covers_minutes(): tuple[int, int]"], "#334155")

    draw_uml_class(d, 55, 1185, 320, "Conflict", [
        "+ conflict_type: str", "+ severity: str", "+ message: str",
        "+ entry_ids: list[int]", "+ suggestion: str",
    ], [], "#DC2626")

    draw_uml_class(d, 395, 1185, 320, "ValidationReport", [
        "+ is_valid: bool", "+ conflict_count: int",
        "+ conflicts: list[Conflict]", "+ checked_rules: list[str]",
    ], ["+ to_dict(): dict"], "#059669")
    draw_arrow(d, 395, 1270, 375, 1270, color="#059669", head="vee")

    # Scheduling Engine
    draw_uml_class(d, 800, 165, 310, "SchedulingStrategy", [
        "+ name: str",
    ], ["+ get_weights(): OptimizationWeights", "+ describe(): str"], PRIMARY, stereotype="abstract")

    draw_uml_class(d, 800, 355, 200, "BalancedStrategy", [], ["+ get_weights()"], "#4F46E5")
    draw_uml_class(d, 1020, 355, 210, "CompactStudentStrategy", [], ["+ get_weights()"], "#4F46E5")
    draw_uml_class(d, 1250, 355, 190, "PreferenceFirstStrategy", [], ["+ get_weights()"], "#4F46E5")
    for cx in [900, 1125, 1345]:
        draw_arrow(d, cx, 355, 955, 290, color=PRIMARY, width=2, hollow=True)

    draw_uml_class(d, 1150, 165, 285, "StrategyFactory", [], [
        "+ create(name: str): Strategy", "+ list_strategies(): list[dict]",
    ], "#4338CA")
    draw_arrow(d, 1150, 220, 1110, 220, color="#4338CA", dashed=True, head="vee")

    draw_uml_class(d, 800, 465, 375, "CPSATScheduler", [
        "- time_limit_seconds: float",
    ], [
        "+ generate(problem, strategy): ScheduleResult",
        "- _build_candidates()",
        "- _add_hard_constraints()",
        "- _add_soft_objective()",
    ], PRIMARY)

    draw_uml_class(d, 1205, 465, 235, "QualityScorer", [], [
        "+ score(entries, ctx): QualityMetrics",
        "- _gap_penalty()",
        "- _preference_hits()",
    ], "#4338CA")
    draw_arrow(d, 1175, 550, 1205, 550, color=PRIMARY, head="vee")

    # Validation Engine
    draw_uml_class(d, 1525, 165, 295, "ValidationRule", [
        "+ rule_name: str",
    ], ["+ validate(entries, ctx): list[Conflict]"], "#047857", stereotype="abstract")

    rules = [
        ("InstructorConflictRule", 1525, 325),
        ("ClassroomConflictRule", 1845, 325),
        ("SectionConflictRule", 1525, 405),
        ("InstructorAvailabilityRule", 1845, 405),
        ("ClassroomCapacityRule", 1525, 485),
        ("LabRequirementRule", 1845, 485),
    ]
    for rname, rx, ry in rules:
        draw_uml_class(d, rx, ry, 295, rname, [], ["+ validate(entries, ctx)"], "#059669")
        d.line((rx + 148, ry, 1672, 275), fill="#059669", width=1)

    draw_uml_class(d, 1525, 580, 615, "ConstraintValidator", [
        "- rules: list[ValidationRule]",
    ], [
        "+ validate(entries, ctx): ValidationReport",
        "+ validate_proposed_edit(entries, updated, ctx): ValidationReport",
    ], "#047857")

    # AI Assistant
    draw_uml_class(d, 800, 815, 310, "AIProviderAdapter", [
        "+ provider_name: str", "+ is_fallback: bool",
    ], ["+ interpret(prompt, ctx): AIActionPayload"], "#B45309", stereotype="abstract")

    draw_uml_class(d, 800, 995, 200, "FallbackRuleAdapter", [], ["+ interpret()"], "#D97706")
    draw_uml_class(d, 1020, 995, 200, "OpenAIAdapter", [], ["+ interpret()"], "#D97706")
    draw_uml_class(d, 1240, 995, 195, "GeminiAdapter", [], ["+ interpret()"], "#D97706")
    for cx in [900, 1120, 1338]:
        draw_arrow(d, cx, 995, 955, 945, color="#B45309", width=2, hollow=True)

    draw_uml_class(d, 1150, 815, 285, "AIProviderFactory", [], [
        "+ create(name, settings): Adapter",
    ], "#B45309")
    draw_arrow(d, 1150, 865, 1110, 865, color="#B45309", dashed=True, head="vee")

    draw_uml_class(d, 800, 1120, 635, "AITimetableAssistant", [
        "- adapter: AIProviderAdapter",
        "- validator: ConstraintValidator",
    ], [
        "+ propose(prompt, version_id): AIProposalResponse",
        "+ apply_proposal(proposal_id, confirmed): ApplyResult",
        "- _resolve_entities(payload, ctx)",
    ], "#B45309")

    # Services & Observer
    draw_uml_class(d, 1525, 815, 615, "TimetableService", [
        "- timetable_repo: TimetableRepository",
        "- scheduler: CPSATScheduler",
        "- validator: ConstraintValidator",
        "- event_bus: EventBus",
    ], [
        "+ generate_and_save(request): TimetableVersion",
        "+ update_entry(version_id, entry_id, patch): EditResult",
        "+ approve_version(version_id): TimetableVersion",
        "+ validate_version(version_id): ValidationReport",
    ], "#0F766E")

    draw_uml_class(d, 1525, 1115, 295, "ExportService", [], [
        "+ export_csv(version): str",
        "+ export_pdf(version): bytes",
    ], "#0F766E")

    draw_uml_class(d, 1845, 1115, 295, "EventBus", [
        "- subscribers: list[Observer]",
    ], [
        "+ subscribe(observer)",
        "+ publish(event_type, msg, sev)",
    ], "#0F766E")

    draw_uml_class(d, 1525, 1265, 615, "ActivityLogObserver", [], [
        "+ on_event(event_type: str, message: str, severity: str): None",
    ], "#0D9488")
    draw_arrow(d, 1990, 1265, 1990, 1225, color="#0D9488", dashed=True, head="vee")

    # Cross-package links
    draw_arrow(d, 1525, 920, 1175, 580, color="#0F766E", width=2, dashed=True, head="vee")
    draw_arrow(d, 1830, 815, 1830, 705, color="#047857", width=2, dashed=True, head="vee")
    draw_arrow(d, 1435, 1200, 1650, 705, color="#B45309", width=2, dashed=True, head="vee")

    img.save(OUT_DIR / "class_diagram.png", "PNG")


def draw_er_table(d: ImageDraw.ImageDraw, x: int, y: int, w: int, name: str,
                  cols: list[tuple[str, str]], color: str = PRIMARY) -> tuple[int, int, int, int]:
    f_t = load_font(15, bold=True)
    f_c = load_font(13, bold=False)
    hh = 34
    rh = 22
    h = hh + len(cols) * rh + 10
    d.rounded_rectangle((x, y, x + w, y + h), radius=6, fill="#FFFFFF", outline=color, width=2)
    d.rectangle((x, y, x + w, y + hh), fill=color)
    draw_centered_text(d, (x, y, x + w, y + hh), name, f_t, "#FFFFFF")
    cy = y + hh + 6
    for cname, ctype in cols:
        d.text((x + 10, cy), cname, font=f_c, fill=TEXT)
        tb = d.textbbox((0, 0), ctype, font=f_c)
        d.text((x + w - (tb[2] - tb[0]) - 10, cy), ctype, font=f_c, fill=MUTED)
        cy += rh
    return (x, y, x + w, y + h)


def make_er_diagram() -> None:
    W, H = 2100, 1320
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    f_lbl = load_font(13, bold=True)

    draw_header(d, W, "Entity Relationship Diagram (ERD)",
                "SQLite Relational Schema — smart_timetable.db (SQLAlchemy 2.0 + Alembic Migrations, PRAGMA foreign_keys=ON)")

    # Row 1: core master tables
    b_sec = draw_er_table(d, 60, 145, 360, "student_sections", [
        ("PK  id", "INTEGER"),
        ("UQ  code", "VARCHAR(30)"),
        ("    name", "VARCHAR(120)"),
        ("    department", "VARCHAR(100)"),
        ("    semester", "INTEGER"),
        ("    student_count", "INTEGER"),
        ("    created_at", "DATETIME"),
    ], "#334155")

    b_ins = draw_er_table(d, 490, 145, 360, "instructors", [
        ("PK  id", "INTEGER"),
        ("UQ  employee_code", "VARCHAR(30)"),
        ("    name", "VARCHAR(120)"),
        ("UQ  email", "VARCHAR(150)"),
        ("    department", "VARCHAR(100)"),
        ("    max_daily_hours", "INTEGER"),
        ("    created_at", "DATETIME"),
    ], "#334155")

    b_room = draw_er_table(d, 920, 145, 360, "classrooms", [
        ("PK  id", "INTEGER"),
        ("UQ  room_number", "VARCHAR(40)"),
        ("    building", "VARCHAR(100)"),
        ("    capacity", "INTEGER"),
        ("    room_type", "VARCHAR(30)"),
        ("    is_available", "BOOLEAN"),
        ("    created_at", "DATETIME"),
    ], "#334155")

    b_slot = draw_er_table(d, 1350, 145, 340, "time_slots", [
        ("PK  id", "INTEGER"),
        ("UQ* day", "VARCHAR(20)"),
        ("UQ* start_time", "VARCHAR(5)"),
        ("UQ* end_time", "VARCHAR(5)"),
        ("    label", "VARCHAR(60)"),
        ("    is_break", "BOOLEAN"),
        ("    slot_order", "INTEGER"),
    ], "#0F766E")

    b_avail = draw_er_table(d, 1740, 145, 310, "instructor_availability", [
        ("PK  id", "INTEGER"),
        ("FK  instructor_id", "INTEGER"),
        ("FK  time_slot_id", "INTEGER"),
        ("    is_available", "BOOLEAN"),
        ("    is_preferred", "BOOLEAN"),
    ], "#0F766E")

    # Row 2: courses, entries, versions
    b_course = draw_er_table(d, 60, 480, 410, "courses", [
        ("PK  id", "INTEGER"),
        ("UQ  course_code", "VARCHAR(30)"),
        ("    title", "VARCHAR(160)"),
        ("    credit_hours", "INTEGER"),
        ("    weekly_sessions", "INTEGER"),
        ("    session_duration_minutes", "INTEGER"),
        ("    is_lab", "BOOLEAN"),
        ("    required_room_type", "VARCHAR(30)"),
        ("FK  instructor_id", "INTEGER"),
        ("FK  section_id", "INTEGER"),
        ("    created_at", "DATETIME"),
    ], PRIMARY)

    b_entry = draw_er_table(d, 660, 480, 430, "timetable_entries", [
        ("PK  id", "INTEGER"),
        ("FK  version_id", "INTEGER"),
        ("FK  course_id", "INTEGER"),
        ("FK  instructor_id", "INTEGER"),
        ("FK  classroom_id", "INTEGER"),
        ("FK  section_id", "INTEGER"),
        ("    session_number", "INTEGER"),
        ("    day", "VARCHAR(20)"),
        ("    start_time", "VARCHAR(5)"),
        ("    end_time", "VARCHAR(5)"),
        ("    is_manual_override", "BOOLEAN"),
        ("    notes", "VARCHAR(255)"),
    ], "#4338CA")

    b_ver = draw_er_table(d, 1280, 480, 410, "timetable_versions", [
        ("PK  id", "INTEGER"),
        ("    name", "VARCHAR(120)"),
        ("    description", "TEXT"),
        ("    status", "VARCHAR(30)"),
        ("    strategy", "VARCHAR(40)"),
        ("    solver_status", "VARCHAR(30)"),
        ("    solve_time_ms", "FLOAT"),
        ("    quality_score", "FLOAT"),
        ("    baseline_score", "FLOAT"),
        ("    conflict_count", "INTEGER"),
        ("    is_active", "BOOLEAN"),
        ("    is_approved", "BOOLEAN"),
        ("    created_at", "DATETIME"),
        ("    updated_at", "DATETIME"),
    ], "#059669")

    # Utility tables
    draw_er_table(d, 1740, 480, 310, "application_settings", [
        ("PK  id", "INTEGER"),
        ("UQ  key", "VARCHAR(80)"),
        ("    value", "TEXT"),
        ("    description", "VARCHAR(255)"),
        ("    updated_at", "DATETIME"),
    ], "#64748B")

    draw_er_table(d, 1740, 710, 310, "activity_logs", [
        ("PK  id", "INTEGER"),
        ("    event_type", "VARCHAR(50)"),
        ("    message", "VARCHAR(300)"),
        ("    severity", "VARCHAR(20)"),
        ("    created_at", "DATETIME"),
    ], "#64748B")

    # Relationships with cardinality labels
    def rel(x1, y1, x2, y2, lbl1="1", lbl2="N", color="#334155"):
        d.line((x1, y1, x2, y2), fill=color, width=2)
        d.text((x1 + 6, y1 - 18), lbl1, font=f_lbl, fill=color)
        d.text((x2 - 18, y2 - 18), lbl2, font=f_lbl, fill=color)

    # sections -> courses
    rel(240, 345, 240, 480, "1", "N", PRIMARY)
    # instructors -> courses
    rel(670, 345, 420, 480, "1", "N", PRIMARY)
    # courses -> entries
    rel(470, 620, 660, 620, "1", "N", "#4338CA")
    # classrooms -> entries
    rel(1080, 345, 920, 480, "1", "N", "#4338CA")
    # instructors -> entries
    rel(740, 345, 810, 480, "1", "N", "#4338CA")
    # versions -> entries (cascade)
    rel(1280, 620, 1090, 620, "1", "N", "#059669")
    # sections -> entries
    d.line((180, 345, 180, 430), fill="#475569", width=2)
    d.line((180, 430, 740, 430), fill="#475569", width=2)
    d.line((740, 430, 740, 480), fill="#475569", width=2)
    d.text((190, 408), "1  →  N (section_id)", font=f_lbl, fill="#475569")
    # time_slots -> availability
    rel(1690, 230, 1740, 230, "1", "N", "#0F766E")
    # instructors -> availability
    d.line((670, 145, 670, 118), fill="#0F766E", width=2)
    d.line((670, 118, 1895, 118), fill="#0F766E", width=2)
    d.line((1895, 118, 1895, 145), fill="#0F766E", width=2)
    d.text((1180, 99), "1  →  N (instructor_availability)", font=f_lbl, fill="#0F766E")

    # Notes bar
    d.rounded_rectangle((60, 940, 2050, 1270), radius=10, fill="#FFFFFF", outline=BORDER, width=2)
    f_h = load_font(17, bold=True)
    f_n = load_font(14, bold=False)
    d.text((90, 965), "Schema Integrity Rules & Indexes", font=f_h, fill=PRIMARY)
    notes = [
        "• Foreign keys are enforced at connection startup via SQLite PRAGMA foreign_keys=ON.",
        "• Composite index (version_id, day, start_time) on timetable_entries accelerates grid queries and interval overlap checks.",
        "• Deleting a timetable_version cascades to all of its timetable_entries (ON DELETE CASCADE).",
        "• Deleting an instructor or time_slot cascades to instructor_availability records.",
        "• Composite unique key UQ*(day, start_time, end_time) prevents duplicate scheduling slot definitions.",
        "• Unique key (instructor_id, time_slot_id) ensures one availability/preference rule per instructor per slot.",
        "• timetable_versions.is_approved can only be set to TRUE when conflict_count == 0 (enforced in TimetableService).",
        "• Alembic migrations manage schema evolution; database file defaults to smart_timetable.db (or %LOCALAPPDATA%\\SmartTimetable\\ in packaged .exe).",
    ]
    cy = 1005
    for n in notes:
        d.text((90, cy), n, font=f_n, fill=TEXT)
        cy += 30

    img.save(OUT_DIR / "er_diagram.png", "PNG")


def draw_flow_box(d: ImageDraw.ImageDraw, cx: int, cy: int, w: int, h: int, text: str,
                  kind: str = "process", font=None) -> tuple[int, int, int, int]:
    x1, y1, x2, y2 = cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2
    if kind == "start":
        d.rounded_rectangle((x1, y1, x2, y2), radius=h // 2, fill=PRIMARY, outline=PRIMARY, width=2)
        draw_centered_text(d, (x1, y1, x2, y2), text, font, "#FFFFFF")
    elif kind == "end":
        d.rounded_rectangle((x1, y1, x2, y2), radius=h // 2, fill="#0F766E", outline="#0F766E", width=2)
        draw_centered_text(d, (x1, y1, x2, y2), text, font, "#FFFFFF")
    elif kind == "error":
        d.rounded_rectangle((x1, y1, x2, y2), radius=10, fill=ERR_BG, outline=ERR_BORDER, width=2)
        draw_centered_text(d, (x1, y1, x2, y2), text, font, "#991B1B")
    elif kind == "success":
        d.rounded_rectangle((x1, y1, x2, y2), radius=10, fill=SUCCESS_BG, outline=SUCCESS_BORDER, width=2)
        draw_centered_text(d, (x1, y1, x2, y2), text, font, "#065F46")
    elif kind == "warn":
        d.rounded_rectangle((x1, y1, x2, y2), radius=10, fill=WARN_BG, outline=WARN_BORDER, width=2)
        draw_centered_text(d, (x1, y1, x2, y2), text, font, "#92400E")
    elif kind == "decision":
        pts = [(cx, y1), (x2, cy), (cx, y2), (x1, cy)]
        d.polygon(pts, fill=PRIMARY_LIGHT, outline=PRIMARY, width=2)
        draw_centered_text(d, (x1 + 28, y1 + 12, x2 - 28, y2 - 12), text, font, TEXT)
    else:
        d.rounded_rectangle((x1, y1, x2, y2), radius=10, fill="#FFFFFF", outline="#475569", width=2)
        draw_centered_text(d, (x1 + 10, y1, x2 - 10, y2), text, font, TEXT)
    return (x1, y1, x2, y2)


def make_application_flowchart() -> None:
    W, H = 1600, 1780
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    f = load_font(14, bold=True)
    f_sm = load_font(13, bold=True)

    draw_header(d, W, "Application Workflow Flowchart",
                "End-to-End Scheduling, Validation, Manual/AI Editing, Approval & Export Lifecycle")

    cx = 640
    # 1. Start
    draw_flow_box(d, cx, 155, 360, 56, "1. Application Starts (Init SQLite DB)", "start", f)
    draw_arrow(d, cx, 183, cx, 218)

    # 2. Load data
    draw_flow_box(d, cx, 256, 440, 74, "2. Enter or Load Scheduling Data\n(Courses, Instructors, Rooms, Sections, Slots)", "process", f)
    draw_arrow(d, cx, 293, cx, 330)

    # 3. Validate input
    draw_flow_box(d, cx, 368, 380, 68, "3. Input Validation\n(Pydantic + Domain Pre-Checks)", "process", f)
    draw_arrow(d, cx, 402, cx, 438)

    # Decision 1
    draw_flow_box(d, cx, 500, 290, 118, "Inputs\nValid?", "decision", f)
    draw_arrow(d, cx + 145, 500, 1080, 500, ERR_BORDER, 2)
    d.text((820, 476), "NO", font=f_sm, fill="#B91C1C")
    draw_flow_box(d, 1270, 500, 380, 74, "Report Input Errors\n& Return to Data Entry", "error", f)
    draw_arrow(d, 1270, 463, 1270, 256, ERR_BORDER, 2, dashed=True, head="none")
    draw_arrow(d, 1270, 256, cx + 220, 256, ERR_BORDER, 2, dashed=True)

    draw_arrow(d, cx, 559, cx, 602, SUCCESS_BORDER, 2)
    d.text((cx + 12, 568), "YES", font=f_sm, fill="#047857")

    # 4-6. Scheduler
    draw_flow_box(d, cx, 646, 460, 84, "4–6. OR-Tools CP-SAT Scheduling Engine\nHard Constraints (C1–C6) + Soft Objectives", "process", f)
    draw_arrow(d, cx, 688, cx, 728)

    # Decision 2: Feasible?
    draw_flow_box(d, cx, 792, 310, 122, "Feasible\nTimetable?", "decision", f)
    draw_arrow(d, cx + 155, 792, 1080, 792, ERR_BORDER, 2)
    d.text((820, 768), "NO", font=f_sm, fill="#B91C1C")
    draw_flow_box(d, 1270, 792, 380, 84, "Report INFEASIBLE Status\n& Bottleneck Diagnostics", "error", f)

    draw_arrow(d, cx, 853, cx, 896, SUCCESS_BORDER, 2)
    d.text((cx + 12, 862), "YES", font=f_sm, fill="#047857")

    # 7. Independent validation
    draw_flow_box(d, cx, 938, 460, 80, "7. Independent Conflict Validation\n(ConstraintValidator — All 6 Rules + Overlaps)", "process", f)
    draw_arrow(d, cx, 978, cx, 1018)

    # Decision 3: Conflicts?
    draw_flow_box(d, cx, 1082, 310, 122, "0 Hard\nConflicts?", "decision", f)
    draw_arrow(d, cx + 155, 1082, 1080, 1082, ERR_BORDER, 2)
    d.text((820, 1058), "NO", font=f_sm, fill="#B91C1C")
    draw_flow_box(d, 1270, 1082, 380, 84, "8. Flag INVALID Version\nDisplay Conflict Report (Block Approval)", "error", f)

    draw_arrow(d, cx, 1143, cx, 1188, SUCCESS_BORDER, 2)
    d.text((cx + 12, 1152), "YES", font=f_sm, fill="#047857")

    # 9. Display timetable
    draw_flow_box(d, cx, 1230, 460, 80, "9. Display Weekly / Filtered Timetable\n& Optimization Quality Metrics", "success", f)
    draw_arrow(d, cx, 1270, cx, 1312)

    # 10. Decision: Edit or AI?
    draw_flow_box(d, cx, 1374, 330, 120, "10. Manual Edit\nor AI Suggestion?", "decision", f)
    draw_arrow(d, cx + 165, 1374, 1060, 1374, WARN_BORDER, 2)
    d.text((820, 1350), "YES", font=f_sm, fill="#B45309")

    draw_flow_box(d, 1270, 1374, 420, 84, "11. Validate Proposed Change\nReject if Conflict / Persist if Valid", "warn", f)
    draw_arrow(d, 1270, 1332, 1270, 1230, WARN_BORDER, 2, dashed=True, head="none")
    draw_arrow(d, 1270, 1230, cx + 230, 1230, WARN_BORDER, 2, dashed=True)

    draw_arrow(d, cx, 1434, cx, 1482, SUCCESS_BORDER, 2)
    d.text((cx + 12, 1446), "NO / DONE", font=f_sm, fill="#047857")

    # 12. Save & Approve
    draw_flow_box(d, cx, 1524, 460, 80, "12. Save Timetable Version\n(Eligible for Approval Only When Valid)", "success", f)
    draw_arrow(d, cx, 1564, cx, 1604)

    # 13. Export & End
    draw_flow_box(d, cx, 1650, 420, 68, "13. Export Timetable (CSV / PDF) — End", "end", f)

    # Side note panel for C1-C6
    d.rounded_rectangle((40, 600, 355, 960), radius=10, fill="#FFFFFF", outline=PRIMARY_BORDER, width=2)
    d.text((60, 620), "Hard Constraints (C1–C6)", font=load_font(15, bold=True), fill=PRIMARY)
    c_lines = [
        "C1. Instructor no overlap",
        "C2. Classroom no overlap",
        "C3. Section no overlap",
        "C4. Instructor availability",
        "C5. Classroom capacity",
        "C6. Lab room requirement",
        "",
        "Overlap Rule:",
        "s1 < t2 AND s2 < t1",
        "(catches partial &",
        "multi-slot overlaps)",
    ]
    cy = 656
    for cl in c_lines:
        d.text((60, cy), cl, font=load_font(13, bold=(cl.startswith("Overlap"))), fill=TEXT if cl else MUTED)
        cy += 26

    img.save(OUT_DIR / "application_flowchart.png", "PNG")


if __name__ == "__main__":
    make_use_case_diagram()
    make_class_diagram()
    make_er_diagram()
    make_application_flowchart()
    print("Generated 4 UML/ER/Flowchart diagrams in:", OUT_DIR)
