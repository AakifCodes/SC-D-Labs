"""Generate the four project diagrams as offline-rendered PNG files."""
from __future__ import annotations

import math
import os
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent
WIDTH = 2200
BACKGROUND = "#F8FAFC"
WHITE = "#FFFFFF"
INK = "#172033"
MUTED = "#526177"
LINE = "#64748B"
BLUE = "#3730A3"
PALE_BLUE = "#EEF2FF"
TEAL = "#0F766E"
PALE_TEAL = "#F0FDFA"
AMBER = "#B45309"
PALE_AMBER = "#FFFBEB"
RED = "#B91C1C"
PALE_RED = "#FEF2F2"
GREEN = "#047857"
PALE_GREEN = "#ECFDF5"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    directory = Path(os.environ.get("WINDIR", "C:\\Windows")) / "Fonts"
    filename = "segoeuib.ttf" if bold else "segoeui.ttf"
    path = directory / filename
    if path.exists():
        return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def canvas(height: int, title: str, subtitle: str) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (WIDTH, height), BACKGROUND)
    drawing = ImageDraw.Draw(image)
    drawing.rectangle((0, 0, WIDTH, 116), fill=BLUE)
    drawing.text((42, 18), title, font=font(32, True), fill=WHITE)
    drawing.text((44, 71), subtitle, font=font(16), fill="#E0E7FF")
    return image, drawing


def centered_text(
    drawing: ImageDraw.ImageDraw,
    bounds: tuple[int, int, int, int],
    value: str,
    text_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    color: str = INK,
    horizontal_padding: int = 18,
) -> None:
    left, top, right, bottom = bounds
    available = max(60, right - left - 2 * horizontal_padding)
    lines: list[str] = []
    for source_line in value.splitlines():
        if not source_line:
            lines.append("")
            continue
        words = source_line.split()
        line = ""
        for word in words:
            candidate = f"{line} {word}".strip()
            if drawing.textbbox((0, 0), candidate, font=text_font)[2] <= available:
                line = candidate
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)

    measured = [drawing.textbbox((0, 0), line or " ", font=text_font) for line in lines]
    line_height = max(1, text_font.size + 5)
    y = top + max(8, (bottom - top - line_height * len(lines)) // 2)
    for line, box in zip(lines, measured):
        x = left + (right - left - (box[2] - box[0])) // 2
        drawing.text((x, y), line, font=text_font, fill=color)
        y += line_height


def panel(
    drawing: ImageDraw.ImageDraw,
    bounds: tuple[int, int, int, int],
    title: str,
    fill: str = WHITE,
    outline: str = "#CBD5E1",
) -> None:
    drawing.rounded_rectangle(bounds, radius=18, fill=fill, outline=outline, width=2)
    drawing.text((bounds[0] + 20, bounds[1] + 16), title, font=font(19, True), fill=INK)


def card(
    drawing: ImageDraw.ImageDraw,
    bounds: tuple[int, int, int, int],
    title: str,
    lines: list[str],
    accent: str = BLUE,
    body_fill: str = WHITE,
    line_size: int = 15,
) -> None:
    left, top, right, bottom = bounds
    drawing.rounded_rectangle(bounds, radius=12, fill=body_fill, outline=accent, width=2)
    header_bottom = top + 44
    drawing.rounded_rectangle((left, top, right, header_bottom + 5), radius=10, fill=accent)
    drawing.rectangle((left, top + 26, right, header_bottom + 5), fill=accent)
    centered_text(drawing, (left + 6, top + 3, right - 6, header_bottom), title, font(17, True), WHITE)
    line_font = font(line_size)
    y = header_bottom + 12
    for line in lines:
        if y + line_size + 4 > bottom - 4:
            drawing.text((left + 14, y), "...", font=line_font, fill=MUTED)
            break
        drawing.text((left + 14, y), line, font=line_font, fill=INK)
        y += line_size + 5


def arrow(
    drawing: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    color: str = LINE,
    width: int = 3,
) -> None:
    drawing.line((*start, *end), fill=color, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    size = 12
    left = (end[0] - size * math.cos(angle - math.pi / 6), end[1] - size * math.sin(angle - math.pi / 6))
    right = (end[0] - size * math.cos(angle + math.pi / 6), end[1] - size * math.sin(angle + math.pi / 6))
    drawing.polygon((end, left, right), fill=color)


def actor(drawing: ImageDraw.ImageDraw, x: int, y: int, label: str) -> None:
    drawing.ellipse((x - 19, y - 70, x + 19, y - 32), fill=PALE_BLUE, outline=BLUE, width=3)
    drawing.line((x, y - 32, x, y + 20), fill=BLUE, width=4)
    drawing.line((x - 29, y - 9, x + 29, y - 9), fill=BLUE, width=4)
    drawing.line((x, y + 19, x - 25, y + 53), fill=BLUE, width=4)
    drawing.line((x, y + 19, x + 25, y + 53), fill=BLUE, width=4)
    centered_text(drawing, (x - 140, y + 56, x + 140, y + 116), label, font(16, True))


def make_class_diagram() -> None:
    image, drawing = canvas(
        1500,
        "Application Class Diagram",
        "Implemented React sign-in, FastAPI RBAC, hashed sessions, relational models, and timetable scheduling",
    )
    panel(drawing, (32, 140, 540, 780), "React client", PALE_BLUE, "#A5B4FC")
    panel(drawing, (570, 140, 1100, 780), "FastAPI auth and API authorization", PALE_TEAL, "#5EEAD4")
    panel(drawing, (1130, 140, 1620, 780), "Authentication service and configuration", PALE_AMBER, "#FCD34D")
    panel(drawing, (1650, 140, 2168, 780), "Persistent authentication models", PALE_GREEN, "#6EE7B7")
    panel(drawing, (32, 825, 2168, 1445), "Timetable API, domain, and business services", WHITE, "#CBD5E1")

    card(drawing, (56, 205, 292, 390), "AuthPage", [
        "Sign in with email/password",
        "Create viewer account",
        "Show validation errors",
    ])
    card(drawing, (310, 205, 516, 390), "AuthProvider", [
        "Restore bearer session",
        "Store token in sessionStorage",
        "Sign out and revoke token",
    ], TEAL)
    card(drawing, (56, 420, 292, 600), "Route guards", [
        "RequireAuth",
        "RequireAdmin",
        "Redirect viewers from admin pages",
    ], TEAL)
    card(drawing, (310, 420, 516, 600), "API client", [
        "Attach Authorization header",
        "Authenticate CSV/PDF downloads",
        "Protect every frontend request",
    ], BLUE)
    card(drawing, (56, 630, 516, 742), "Role-aware AppLayout", [
        "Admins: all scheduling pages",
        "Viewers: dashboard, read-only timetable, conflicts, exports",
    ], TEAL, line_size=14)

    card(drawing, (594, 205, 854, 390), "Authentication router", [
        "POST /auth/signup (viewer)",
        "POST /auth/login",
        "GET /auth/me",
        "POST /auth/logout",
    ], TEAL)
    card(drawing, (872, 205, 1076, 390), "Request guards", [
        "get_current_user",
        "Verify session and account",
        "Reject missing/expired tokens",
    ], BLUE)
    card(drawing, (594, 420, 854, 600), "Signup / signin schemas", [
        "Normalized email",
        "Viewer password >= 12 characters",
        "Never accept a public admin role",
    ], TEAL)
    card(drawing, (872, 420, 1076, 600), "Write authorization", [
        "Authenticate all business API calls",
        "GET: admin and viewer",
        "Writes: admin only (403)",
    ], RED, PALE_RED)
    card(drawing, (594, 630, 1076, 742), "Admin-only API operations", [
        "Courses, rooms, instructors, sections, settings",
        "Timetable generation, editing, validation, approval",
    ], BLUE, line_size=14)

    card(drawing, (1154, 205, 1596, 390), "Auth service", [
        "Salted PBKDF2-HMAC-SHA256 password hashes",
        "Constant-time password verification",
        "SHA-256 bearer-token lookup digests",
        "Random, revocable 12-hour sessions",
    ], AMBER)
    card(drawing, (1154, 420, 1596, 600), "First-run account settings", [
        "INITIAL_ADMIN_EMAIL / PASSWORD",
        "INITIAL_VIEWER_EMAIL / PASSWORD",
        "Provision missing accounts once",
        "Never replace an existing password",
    ], AMBER)
    card(drawing, (1154, 630, 1596, 742), "Account policy", [
        "Default demo credentials are documented",
        "Change before sharing/deployment",
    ], RED, PALE_RED, line_size=14)

    card(drawing, (1674, 205, 2144, 430), "User", [
        "id, name, unique normalized email",
        "password_hash (never plaintext)",
        "role CHECK: admin | viewer",
        "is_active, created_at",
    ], GREEN)
    card(drawing, (1674, 472, 2144, 680), "AuthSession", [
        "user_id FK → users.id ON DELETE CASCADE",
        "token_hash (unique SHA-256 digest)",
        "expires_at, created_at",
    ], GREEN)
    drawing.text((1682, 710), "One account can revoke many sessions.", font=font(14), fill=MUTED)

    arrow(drawing, (292, 296), (310, 296), TEAL)
    arrow(drawing, (516, 296), (594, 296), BLUE)
    arrow(drawing, (854, 296), (872, 296), BLUE)
    arrow(drawing, (1076, 296), (1154, 296), AMBER)
    arrow(drawing, (1596, 296), (1674, 296), GREEN)
    arrow(drawing, (1596, 530), (1674, 530), GREEN)
    arrow(drawing, (292, 510), (310, 510), TEAL)
    arrow(drawing, (854, 510), (872, 510), RED)

    card(drawing, (60, 900, 506, 1080), "Business API routers", [
        "Authenticated GETs for both roles",
        "All business writes require admin",
        "CSV/PDF exports are authenticated GETs",
    ], BLUE)
    card(drawing, (560, 900, 1010, 1080), "TimetableService", [
        "Generate and save timetable versions",
        "Validate and approve schedules",
        "Enforce six hard scheduling constraints",
    ], TEAL)
    card(drawing, (1065, 900, 1520, 1080), "CPSATScheduler", [
        "OR-Tools CP-SAT schedule generation",
        "Hard constraints and soft objectives",
    ], BLUE)
    card(drawing, (1575, 900, 2125, 1080), "ConstraintValidator", [
        "Six independent validation rules",
        "Reject conflicting schedule edits",
    ], GREEN)
    card(drawing, (560, 1140, 1010, 1345), "TimetableVersion", [
        "status, strategy, solver_status",
        "quality score, conflicts, approval",
        "owns scheduled entries",
    ], TEAL)
    card(drawing, (1065, 1140, 1520, 1345), "TimetableEntry", [
        "course, instructor, classroom, section",
        "day, start_time, end_time",
        "half-open interval overlap checking",
    ], BLUE)

    arrow(drawing, (506, 990), (560, 990), BLUE)
    arrow(drawing, (1010, 990), (1065, 990), TEAL)
    arrow(drawing, (1520, 990), (1575, 990), GREEN)
    arrow(drawing, (790, 1080), (790, 1140), TEAL)
    arrow(drawing, (1010, 1236), (1065, 1236), BLUE)
    drawing.text((1600, 1160), "User 1 -- 0..* AuthSession", font=font(17, True), fill=GREEN)

    image.save(OUT_DIR / "class_diagram.png")


def draw_entity(
    drawing: ImageDraw.ImageDraw,
    bounds: tuple[int, int, int, int],
    name: str,
    fields: list[str],
    accent: str = BLUE,
) -> None:
    card(drawing, bounds, name, fields, accent, WHITE, line_size=14)


def make_er_diagram() -> None:
    image, drawing = canvas(
        1630,
        "Database Entity Relationship Diagram",
        "SQLAlchemy tables and foreign keys, including users, hashed login sessions, and timetable persistence",
    )
    columns = [55, 758, 1461]
    rows = [142, 428, 714, 1000]
    width, height = 650, 252
    entities = [
        ("student_sections", ["PK id", "UNIQUE code", "name, department, semester", "student_count, created_at"], BLUE),
        ("instructors", ["PK id", "UNIQUE employee_code", "UNIQUE nullable email", "name, department, max_daily_hours"], BLUE),
        ("classrooms", ["PK id", "UNIQUE room_number", "building, capacity, room_type", "is_available, created_at"], BLUE),
        ("courses", ["PK id, UNIQUE course_code", "title, credit_hours", "weekly_sessions, session_duration_minutes", "is_lab, required_room_type", "FK instructor_id, FK section_id"], TEAL),
        ("time_slots", ["PK id", "day, start_time, end_time", "label, is_break, slot_order", "UNIQUE (day, start, end)"], TEAL),
        ("timetable_versions", ["PK id, name, description", "status, strategy, solver_status", "solve_time_ms, quality_score, baseline_score", "conflict_count, is_active, is_approved", "created_at, updated_at"], GREEN),
        ("instructor_availability", ["PK id", "FK instructor_id → instructors.id", "FK time_slot_id → time_slots.id", "is_available, is_preferred", "UNIQUE (instructor_id, time_slot_id)"], TEAL),
        ("timetable_entries", ["PK id, FK version_id (cascade)", "FK course_id, instructor_id", "FK classroom_id, section_id", "session_number, day, start_time, end_time", "is_manual_override, notes"], GREEN),
        ("application_settings", ["PK id", "UNIQUE key", "value, description", "updated_at"], MUTED),
        ("users", ["PK id", "UNIQUE email, name", "PBKDF2 password_hash", "role CHECK: admin | viewer", "is_active, created_at"], BLUE),
        ("auth_sessions", ["PK id", "FK user_id → users.id (cascade)", "UNIQUE SHA-256 token_hash", "expires_at, created_at"], GREEN),
        ("activity_logs", ["PK id", "event_type, message", "severity, created_at"], MUTED),
    ]

    anchors: dict[str, tuple[int, int, int, int]] = {}
    placements = [
        ("student_sections", 0, 0), ("instructors", 1, 0), ("classrooms", 2, 0),
        ("courses", 0, 1), ("time_slots", 1, 1), ("timetable_versions", 2, 1),
        ("instructor_availability", 0, 2), ("timetable_entries", 1, 2), ("application_settings", 2, 2),
        ("users", 0, 3), ("auth_sessions", 1, 3), ("activity_logs", 2, 3),
    ]
    by_name = {name: (fields, accent) for name, fields, accent in entities}
    for name, column, row in placements:
        x, y = columns[column], rows[row]
        anchors[name] = (x, y, x + width, y + height)

    relationships = [
        ("sections 1 → N courses", "student_sections", "courses"),
        ("instructors 1 → N courses", "instructors", "courses"),
        ("courses 1 → N timetable_entries", "courses", "timetable_entries"),
        ("instructors 1 → N timetable_entries", "instructors", "timetable_entries"),
        ("classrooms 1 → N timetable_entries", "classrooms", "timetable_entries"),
        ("sections 1 → N timetable_entries", "student_sections", "timetable_entries"),
        ("versions 1 → N entries (cascade)", "timetable_versions", "timetable_entries"),
        ("instructors 1 → N availability", "instructors", "instructor_availability"),
        ("time slots 1 → N availability", "time_slots", "instructor_availability"),
        ("users 1 → N sessions (cascade)", "users", "auth_sessions"),
    ]

    for relation_index, (_, source, target) in enumerate(relationships):
        source_box = anchors.get(source)
        target_box = anchors.get(target)
        if source_box and target_box:
            sx, sy, sw, sh = source_box
            tx, ty, tw, th = target_box
            arrow(drawing, (sx + sw // 2, sy + sh), (tx + tw // 2, ty), "#B8C5D6", 2)

    for name, column, row in placements:
        x, y = columns[column], rows[row]
        fields, accent = by_name[name]
        bounds = (x, y, x + width, y + height)
        draw_entity(drawing, bounds, name, fields, accent)

    panel(drawing, (55, 1292, 2145, 1598), "One-to-many relationships (FK target ← dependent row)", WHITE)
    relation_font = font(14)
    for index, (label, _, _) in enumerate(relationships):
        column, row = index % 2, index // 2
        x = 82 + column * 1010
        y = 1342 + row * 42
        drawing.text((x, y), f"• {label}", font=relation_font, fill=INK)
    drawing.text(
        (1110, 1545),
        "SQLite foreign keys: PRAGMA foreign_keys=ON. Login passwords and bearer tokens are never stored in plaintext.",
        font=font(13),
        fill=MUTED,
    )
    image.save(OUT_DIR / "er_diagram.png")


def make_use_case_diagram() -> None:
    image, drawing = canvas(
        1420,
        "Role-Based Use Case Diagram",
        "Public registration creates read-only viewers; administrator permissions are provisioned and enforced by the API",
    )
    boundary = (220, 150, 1855, 1355)
    drawing.rounded_rectangle(boundary, radius=18, fill=WHITE, outline=BLUE, width=3)
    drawing.text((340, 168), "Smart University Timetable Generator", font=font(20, True), fill=BLUE)
    actor(drawing, 130, 430, "Visitor")
    actor(drawing, 130, 830, "Student / Teacher\nViewer")
    actor(drawing, 2050, 700, "Academic\nAdministrator")

    use_cases = [
        (440, 290, "Sign in with email and password", PALE_BLUE, BLUE),
        (440, 405, "Sign up (create viewer only)", PALE_TEAL, TEAL),
        (440, 555, "Sign out and revoke session", WHITE, LINE),
        (870, 290, "View dashboard", WHITE, LINE),
        (870, 405, "View and filter weekly timetable", WHITE, LINE),
        (870, 520, "Review published conflict report", WHITE, LINE),
        (870, 635, "Download authenticated CSV / PDF", WHITE, LINE),
        (1330, 290, "Manage academic data and time slots", PALE_BLUE, BLUE),
        (1330, 405, "Generate timetable (OR-Tools)", PALE_BLUE, BLUE),
        (1330, 520, "Edit and independently validate", PALE_BLUE, BLUE),
        (1330, 635, "Approve and restore versions", PALE_BLUE, BLUE),
        (1330, 750, "Configure application and demo data", PALE_BLUE, BLUE),
        (1330, 865, "Use AI timetable assistant", PALE_AMBER, AMBER),
    ]
    bounds: dict[str, tuple[int, int, int, int]] = {}
    labels = [
        "Visitor sign in", "Viewer-only sign up", "Sign out", "Dashboard",
        "Timetable", "Conflicts", "Export", "Academic data", "Generate",
        "Edit/validate", "Approve/restore", "Configuration", "AI assistant",
    ]
    for (cx, cy, title, fill, accent), key in zip(use_cases, labels):
        box = (cx - 182, cy - 40, cx + 182, cy + 40)
        drawing.ellipse(box, fill=fill, outline=accent, width=2)
        centered_text(drawing, box, title, font(15, True))
        bounds[key] = box

    for visitor_key in ("Visitor sign in", "Viewer-only sign up"):
        start = (188, 405)
        target = bounds[visitor_key]
        arrow(drawing, start, (target[0], (target[1] + target[3]) // 2), BLUE, 2)

    arrow(drawing, (188, 820), (bounds["Sign out"][0], 555), TEAL, 2)
    arrow(drawing, (188, 690), (650, 690), TEAL, 2)
    arrow(drawing, (650, 690), (650, 290), TEAL, 2)
    arrow(drawing, (650, 290), (bounds["Dashboard"][0], 290), TEAL, 2)

    arrow(drawing, (2010, 700), (1530, 700), BLUE, 2)
    arrow(drawing, (1530, 700), (1530, 290), BLUE, 2)
    arrow(drawing, (1530, 290), (bounds["Academic data"][2], 290), BLUE, 2)

    card(drawing, (475, 1000, 1250, 1285), "Every protected business API request", [
        "Admin and viewer must have an active bearer session.",
        "Viewers can read dashboards, schedules, time slots and exports.",
        "Every create, edit, approval, and settings write requires admin.",
        "A viewer write request returns HTTP 403; browser page guards are additional protection.",
    ], RED, PALE_RED)
    card(drawing, (1300, 1000, 1775, 1195), "First-run admin setup", [
        "Configured initial admin account",
        "Never created via public sign-up",
        "Change sample passwords before sharing",
    ], AMBER, PALE_AMBER)
    drawing.text((340, 1320), "Students and teachers can register as viewers. The requested role is fixed server-side to viewer.", font=font(15, True), fill=TEAL)
    image.save(OUT_DIR / "use_case_diagram.png")


def rounded_flow_box(
    drawing: ImageDraw.ImageDraw,
    bounds: tuple[int, int, int, int],
    text: str,
    fill: str = WHITE,
    outline: str = BLUE,
) -> None:
    drawing.rounded_rectangle(bounds, radius=15, fill=fill, outline=outline, width=2)
    centered_text(drawing, bounds, text, font(16, True), INK)


def diamond(
    drawing: ImageDraw.ImageDraw,
    center: tuple[int, int],
    width: int,
    height: int,
    text: str,
) -> None:
    x, y = center
    points = [(x, y - height // 2), (x + width // 2, y), (x, y + height // 2), (x - width // 2, y)]
    drawing.polygon(points, fill=PALE_BLUE, outline=BLUE, width=3)
    centered_text(drawing, (x - width // 3, y - height // 3, x + width // 3, y + height // 3), text, font(16, True))


def make_application_flowchart() -> None:
    image, drawing = canvas(
        2250,
        "Application Authentication and Scheduling Flow",
        "First-run account setup, viewer-only registration, protected read/write operations, timetable validation, and sign-out",
    )
    center = 890
    rounded_flow_box(drawing, (center - 195, 145, center + 195, 215), "START — Launch application", BLUE, BLUE)
    centered_text(drawing, (center - 180, 155, center + 180, 205), "START — Launch application", font(16, True), WHITE)
    arrow(drawing, (center, 215), (center, 276))

    rounded_flow_box(drawing, (center - 290, 276, center + 290, 362), "Initialize database; preserve existing schedules\nCreate missing configured example accounts", PALE_BLUE, BLUE)
    arrow(drawing, (center, 362), (center, 432))

    diamond(drawing, (center, 505), 360, 132, "Sign-up or sign-in?")
    arrow(drawing, (center - 180, 505), (385, 505), TEAL)
    arrow(drawing, (center + 180, 505), (1395, 505), BLUE)
    drawing.text((480, 478), "SIGN UP", font=font(14, True), fill=TEAL)
    drawing.text((1190, 478), "SIGN IN", font=font(14, True), fill=BLUE)
    rounded_flow_box(drawing, (120, 565, 650, 680), "Validate name, email and >= 12-character password\nAlways create role=viewer", PALE_TEAL, TEAL)
    rounded_flow_box(drawing, (1130, 565, 1660, 680), "Look up account and verify salted PBKDF2 password\nReject inactive accounts and invalid passwords", PALE_BLUE, BLUE)

    arrow(drawing, (385, 680), (385, 735), TEAL)
    diamond(drawing, (385, 805), 310, 120, "Email already registered?")
    arrow(drawing, (385, 865), (385, 925), TEAL)
    drawing.text((398, 880), "NO", font=font(14, True), fill=TEAL)
    rounded_flow_box(drawing, (150, 925, 620, 1015), "Create viewer account and sign in", PALE_GREEN, GREEN)
    arrow(drawing, (230, 805), (90, 805), RED)
    rounded_flow_box(drawing, (35, 770, 225, 848), "409 — email exists", PALE_RED, RED)
    drawing.text((230, 776), "YES", font=font(14, True), fill=RED)
    arrow(drawing, (1395, 680), (1395, 735), BLUE)
    diamond(drawing, (1395, 805), 310, 120, "Credentials valid?")
    arrow(drawing, (1395, 865), (1395, 925), BLUE)
    drawing.text((1408, 880), "YES", font=font(14, True), fill=BLUE)
    rounded_flow_box(drawing, (1160, 925, 1630, 1015), "Create random 12-hour session\nStore token SHA-256 digest", PALE_GREEN, GREEN)
    arrow(drawing, (1550, 805), (1690, 805), RED)
    rounded_flow_box(drawing, (1630, 770, 1860, 848), "401 — sign-in error", PALE_RED, RED)

    arrow(drawing, (385, 1015), (385, 1083), GREEN)
    arrow(drawing, (1395, 1015), (1395, 1083), GREEN)
    arrow(drawing, (385, 1083), (1395, 1083), GREEN)
    arrow(drawing, (center, 1083), (center, 1152), GREEN)
    rounded_flow_box(drawing, (center - 290, 1152, center + 290, 1238), "Authenticate bearer session; load stored user role", PALE_BLUE, BLUE)
    arrow(drawing, (center, 1238), (center, 1310))
    diamond(drawing, (center, 1380), 350, 124, "Role = admin?")
    arrow(drawing, (center - 175, 1380), (410, 1380), BLUE)
    arrow(drawing, (center + 175, 1380), (1370, 1380), TEAL)
    drawing.text((570, 1352), "ADMIN", font=font(14, True), fill=BLUE)
    drawing.text((1190, 1352), "VIEWER", font=font(14, True), fill=TEAL)
    rounded_flow_box(drawing, (120, 1442, 700, 1560), "Read dashboard, published timetables,\nconflict reports and CSV/PDF exports", PALE_TEAL, TEAL)
    rounded_flow_box(drawing, (1080, 1442, 1660, 1560), "Manage academic data, generate schedules,\nvalidate, edit, approve and configure", PALE_BLUE, BLUE)

    arrow(drawing, (410, 1560), (410, 1630), TEAL)
    diamond(drawing, (410, 1705), 330, 125, "Viewer tries a write request?")
    arrow(drawing, (575, 1705), (745, 1705), RED)
    drawing.text((610, 1675), "YES", font=font(14, True), fill=RED)
    rounded_flow_box(drawing, (735, 1660, 1010, 1750), "403 Forbidden\nNo data changed", PALE_RED, RED)
    arrow(drawing, (1080, 1498), (1025, 1498), BLUE)
    arrow(drawing, (1025, 1498), (1025, 1630), BLUE)
    rounded_flow_box(drawing, (1065, 1630, 1745, 1765), "Admin generates schedule: OR-Tools CP-SAT\nIndependent C1–C6 validation\nSave valid version; block approval if conflicts exist", PALE_GREEN, GREEN)
    arrow(drawing, (410, 1767), (410, 1855), GREEN)
    drawing.text((425, 1790), "NO", font=font(14, True), fill=GREEN)
    arrow(drawing, (1405, 1765), (1405, 1855), GREEN)
    arrow(drawing, (410, 1855), (1405, 1855), GREEN)
    arrow(drawing, (center, 1855), (center, 1920), BLUE)
    rounded_flow_box(drawing, (center - 290, 1920, center + 290, 2015), "Read response, view or export timetable\nSign out: revoke active session", PALE_BLUE, BLUE)
    arrow(drawing, (center, 2015), (center, 2075), BLUE)
    rounded_flow_box(drawing, (center - 165, 2075, center + 165, 2140), "END", GREEN, GREEN)
    centered_text(drawing, (center - 160, 2080, center + 160, 2130), "END", font(16, True), WHITE)

    image.save(OUT_DIR / "application_flowchart.png")


if __name__ == "__main__":
    make_class_diagram()
    make_er_diagram()
    make_use_case_diagram()
    make_application_flowchart()
    print("Generated four authentication-aware project diagrams in:", OUT_DIR)
