"""Generate the four project diagrams as offline-rendered PNG files."""
from __future__ import annotations

import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path(__file__).resolve().parent / "A_Diagrams"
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


def wrap_lines(
    drawing: ImageDraw.ImageDraw,
    value: str,
    text_font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    available: int,
) -> list[str]:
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
    return lines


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
    lines = wrap_lines(drawing, value, text_font, available)
    measured = [drawing.textbbox((0, 0), line or " ", font=text_font) for line in lines]
    line_height = max(1, text_font.size + 5)
    y = top + max(6, (bottom - top - line_height * len(lines)) // 2)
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
    line_size: int = 14,
    header_size: int = 16,
) -> None:
    left, top, right, bottom = bounds
    drawing.rounded_rectangle(bounds, radius=12, fill=body_fill, outline=accent, width=2)
    header_bottom = top + 44
    drawing.rounded_rectangle((left, top, right, header_bottom + 5), radius=10, fill=accent)
    drawing.rectangle((left, top + 26, right, header_bottom + 5), fill=accent)
    centered_text(
        drawing,
        (left + 8, top + 3, right - 8, header_bottom),
        title,
        font(header_size, True),
        WHITE,
        horizontal_padding=8,
    )
    line_font = font(line_size)
    available = max(60, right - left - 24)
    y = header_bottom + 10
    for raw_line in lines:
        wrapped = wrap_lines(drawing, raw_line, line_font, available)
        for line in wrapped:
            if y + line_size + 4 > bottom - 6:
                drawing.text((left + 12, y), "...", font=line_font, fill=MUTED)
                return
            drawing.text((left + 12, y), line, font=line_font, fill=INK)
            y += line_size + 5


def uml_class_box(
    drawing: ImageDraw.ImageDraw,
    bounds: tuple[int, int, int, int],
    name: str,
    attributes: list[str],
    methods: list[str],
    stereotype: str = "",
    accent: str = BLUE,
    body_fill: str = WHITE,
    line_size: int = 13,
) -> None:
    """Draw a strict 3-compartment UML class box (Name, Attributes, Operations)."""
    left, top, right, bottom = bounds
    drawing.rectangle(bounds, fill=body_fill, outline=accent, width=2)
    header_h = 48 if stereotype else 36
    drawing.rectangle((left, top, right, top + header_h), fill=accent)
    if stereotype:
        centered_text(drawing, (left + 6, top + 2, right - 6, top + 20), f"<<{stereotype}>>", font(12), "#E0E7FF", 6)
        centered_text(drawing, (left + 6, top + 18, right - 6, top + header_h), name, font(15, True), WHITE, 6)
    else:
        centered_text(drawing, (left + 6, top + 2, right - 6, top + header_h), name, font(15, True), WHITE, 6)

    line_font = font(line_size)
    available = max(60, right - left - 20)
    y = top + header_h + 7
    for raw_attr in attributes:
        for line in wrap_lines(drawing, raw_attr, line_font, available):
            drawing.text((left + 10, y), line, font=line_font, fill=INK)
            y += line_size + 4

    y += 3
    drawing.line((left, y, right, y), fill=accent, width=2)
    y += 6

    for raw_method in methods:
        for line in wrap_lines(drawing, raw_method, line_font, available):
            if y + line_size + 4 > bottom - 4:
                drawing.text((left + 10, y), "...", font=line_font, fill=MUTED)
                return
            drawing.text((left + 10, y), line, font=line_font, fill=INK)
            y += line_size + 4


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


def open_arrow_head(drawing: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], color: str, width: int = 2) -> None:
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    size = 12
    left = (end[0] - size * math.cos(angle - math.pi / 6), end[1] - size * math.sin(angle - math.pi / 6))
    right = (end[0] - size * math.cos(angle + math.pi / 6), end[1] - size * math.sin(angle + math.pi / 6))
    drawing.line((*end, *left), fill=color, width=width)
    drawing.line((*end, *right), fill=color, width=width)


def dashed_line(drawing: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], color: str = LINE, width: int = 2, dash: int = 10, gap: int = 7) -> None:
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    dist = math.hypot(dx, dy)
    if dist == 0:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        seg_end = min(pos + dash, dist)
        p1 = (start[0] + ux * pos, start[1] + uy * pos)
        p2 = (start[0] + ux * seg_end, start[1] + uy * seg_end)
        drawing.line((*p1, *p2), fill=color, width=width)
        pos += dash + gap


def dashed_arrow(
    drawing: ImageDraw.ImageDraw,
    points: list[tuple[int, int]],
    color: str = LINE,
    width: int = 2,
    label: str = "",
    label_pos: tuple[int, int] | None = None,
) -> None:
    for a, b in zip(points[:-1], points[1:]):
        dashed_line(drawing, a, b, color=color, width=width)
    open_arrow_head(drawing, points[-2], points[-1], color=color, width=width)
    if label and label_pos:
        lbl_font = font(12, True)
        bbox = drawing.textbbox(label_pos, label, font=lbl_font)
        drawing.rectangle((bbox[0] - 4, bbox[1] - 2, bbox[2] + 4, bbox[3] + 2), fill=WHITE)
        drawing.text(label_pos, label, font=lbl_font, fill=color)


def composition_arrow(
    drawing: ImageDraw.ImageDraw,
    start: tuple[int, int],
    end: tuple[int, int],
    color: str = LINE,
    width: int = 2,
) -> None:
    """Draw a UML composition line (filled diamond at start, open arrow at end)."""
    drawing.line((*start, *end), fill=color, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    d = 10
    p1 = (start[0] + d * math.cos(angle - math.pi / 6), start[1] + d * math.sin(angle - math.pi / 6))
    p2 = (start[0] + 1.8 * d * math.cos(angle), start[1] + 1.8 * d * math.sin(angle))
    p3 = (start[0] + d * math.cos(angle + math.pi / 6), start[1] + d * math.sin(angle + math.pi / 6))
    drawing.polygon((start, p1, p2, p3), fill=color)
    open_arrow_head(drawing, start, end, color=color, width=width)


def polyline_arrow(
    drawing: ImageDraw.ImageDraw,
    points: list[tuple[int, int]],
    color: str = LINE,
    width: int = 3,
) -> None:
    if len(points) < 2:
        return
    for a, b in zip(points[:-2], points[1:-1]):
        drawing.line((*a, *b), fill=color, width=width)
    arrow(drawing, points[-2], points[-1], color=color, width=width)


def crows_foot_connector(
    drawing: ImageDraw.ImageDraw,
    points: list[tuple[int, int]],
    color: str = LINE,
    width: int = 2,
) -> None:
    """Draw an orthogonal Crow's Foot 1-to-many (|| --- <o) connector.
    points[0] is the '1' (parent PK) side; points[-1] is the 'N' (child FK) side.
    """
    if len(points) < 2:
        return
    for a, b in zip(points[:-1], points[1:]):
        drawing.line((*a, *b), fill=color, width=width)

    # '1' side: double perpendicular bar (||) near points[0]
    p0, p1 = points[0], points[1]
    a0 = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    perp = a0 + math.pi / 2
    for offset in (7, 13):
        cx = p0[0] + offset * math.cos(a0)
        cy = p0[1] + offset * math.sin(a0)
        x1, y1 = cx + 8 * math.cos(perp), cy + 8 * math.sin(perp)
        x2, y2 = cx - 8 * math.cos(perp), cy - 8 * math.sin(perp)
        drawing.line((x1, y1, x2, y2), fill=color, width=width)

    # 'N' side: crow's foot (three-prong fork) at points[-1] + circle (0..N)
    pn_prev, pn = points[-2], points[-1]
    an = math.atan2(pn[1] - pn_prev[1], pn[0] - pn_prev[0])
    perp_n = an + math.pi / 2
    fork_base_x = pn[0] - 12 * math.cos(an)
    fork_base_y = pn[1] - 12 * math.sin(an)
    for sign in (-1, 1):
        tx = pn[0] + sign * 9 * math.cos(perp_n)
        ty = pn[1] + sign * 9 * math.sin(perp_n)
        drawing.line((fork_base_x, fork_base_y, tx, ty), fill=color, width=width)
    # Optionality circle 'o' behind the crow's foot
    cx = pn[0] - 19 * math.cos(an)
    cy = pn[1] - 19 * math.sin(an)
    drawing.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=BACKGROUND, outline=color, width=width)


def actor(drawing: ImageDraw.ImageDraw, x: int, y: int, label: str) -> None:
    drawing.ellipse((x - 19, y - 70, x + 19, y - 32), fill=PALE_BLUE, outline=BLUE, width=3)
    drawing.line((x, y - 32, x, y + 20), fill=BLUE, width=4)
    drawing.line((x - 29, y - 9, x + 29, y - 9), fill=BLUE, width=4)
    drawing.line((x, y + 19, x - 25, y + 53), fill=BLUE, width=4)
    drawing.line((x, y + 19, x + 25, y + 53), fill=BLUE, width=4)
    centered_text(drawing, (x - 140, y + 56, x + 140, y + 116), label, font(16, True))


def make_class_diagram() -> None:
    image, drawing = canvas(
        1560,
        "Application Class Diagram",
        "Strict UML class representation of React client, FastAPI auth/RBAC, services, scheduler, validator, and ORM entities",
    )
    panel(drawing, (30, 140, 560, 770), "Frontend (React)", PALE_BLUE, "#A5B4FC")
    panel(drawing, (584, 140, 1140, 770), "API & Authorization (FastAPI)", PALE_TEAL, "#5EEAD4")
    panel(drawing, (1164, 140, 1656, 770), "Authentication & Config", PALE_AMBER, "#FCD34D")
    panel(drawing, (1680, 140, 2170, 770), "Auth Persistence (SQLAlchemy)", PALE_GREEN, "#6EE7B7")
    panel(drawing, (30, 805, 2170, 1525), "Scheduling Domain, Services & Persistence", WHITE, "#CBD5E1")

    # Frontend UML classes
    uml_class_box(
        drawing, (52, 200, 286, 405), "AuthPage",
        ["- mode: 'login' | 'signup'", "- error: str | None"],
        ["+ signIn(email, pw): Promise", "+ signUp(name, email, pw): Promise"],
        stereotype="component", accent=BLUE,
    )
    uml_class_box(
        drawing, (306, 200, 540, 405), "AuthProvider",
        ["+ user: User | None", "+ isAdmin: bool", "+ loading: bool"],
        ["+ signIn(creds): Promise<User>", "+ signUp(creds): Promise<User>", "+ signOut(): Promise<void>"],
        stereotype="context", accent=TEAL,
    )
    uml_class_box(
        drawing, (52, 435, 286, 610), "RouteGuards",
        ["- session: AuthContext"],
        ["+ RequireAuth(): JSX", "+ RequireAdmin(): JSX"],
        stereotype="component", accent=TEAL,
    )
    uml_class_box(
        drawing, (306, 435, 540, 610), "APIClient",
        ["- baseURL: str = '/api'"],
        ["+ attachBearerToken(cfg)", "+ downloadExport(path): Blob"],
        stereotype="service", accent=BLUE,
    )
    uml_class_box(
        drawing, (52, 635, 540, 748), "AppLayout",
        ["- isAdmin: bool"],
        ["+ renderRoleAwareNav(isAdmin): JSX"],
        stereotype="component", accent=TEAL,
    )

    # FastAPI Auth & RBAC UML classes
    uml_class_box(
        drawing, (606, 200, 864, 405), "AuthRouter",
        ["+ prefix: str = '/api/auth'"],
        ["+ sign_up(SignUpRequest): SessionResponse", "+ sign_in(SignInRequest): SessionResponse", "+ me(User): UserResponse", "+ logout(creds): None"],
        stereotype="router", accent=TEAL,
    )
    uml_class_box(
        drawing, (882, 200, 1118, 405), "AuthGuard",
        ["- bearer: HTTPBearer"],
        ["+ get_current_user(token, db): User", "+ authorize_api_mutations(req, user): User"],
        stereotype="dependency", accent=RED, body_fill=PALE_RED,
    )
    uml_class_box(
        drawing, (606, 435, 864, 625), "SignUpRequest",
        ["+ name: str", "+ email: EmailStr", "+ password: str (min=12)"],
        ["+ normalize_email(): str"],
        stereotype="schema", accent=TEAL,
    )
    uml_class_box(
        drawing, (882, 435, 1118, 625), "SignInRequest",
        ["+ email: EmailStr", "+ password: str"],
        ["+ normalize_email(): str"],
        stereotype="schema", accent=BLUE,
    )

    # Auth Service & Settings UML classes
    uml_class_box(
        drawing, (1186, 200, 1634, 435), "AuthService",
        ["+ PASSWORD_HASH_ITERATIONS: int = 600000", "+ SESSION_DURATION: timedelta = 12h"],
        ["+ hash_password(pw: str): str", "+ verify_password(pw: str, hash: str): bool", "+ provision_demo_accounts(db: Session): None", "+ create_session(db: Session, user: User): tuple", "+ session_token_hash(token: str): str"],
        stereotype="service", accent=AMBER,
    )
    uml_class_box(
        drawing, (1186, 470, 1634, 690), "Settings",
        ["+ initial_admin_email: str", "+ initial_admin_password: str", "+ initial_viewer_email: str", "+ initial_viewer_password: str"],
        ["+ get_settings(): Settings"],
        stereotype="configuration", accent=AMBER,
    )

    # Persistent Auth Models
    uml_class_box(
        drawing, (1702, 200, 2148, 435), "User",
        ["+ id: int <<PK>>", "+ name: str", "+ email: str <<UNIQUE>>", "- password_hash: str", "+ role: 'admin' | 'viewer'", "+ is_active: bool", "+ created_at: datetime"],
        ["+ sessions: list[AuthSession]"],
        stereotype="entity", accent=GREEN,
    )
    uml_class_box(
        drawing, (1702, 505, 2148, 705), "AuthSession",
        ["+ id: int <<PK>>", "+ user_id: int <<FK>>", "- token_hash: str <<UNIQUE>>", "+ expires_at: datetime", "+ created_at: datetime"],
        ["+ user: User"],
        stereotype="entity", accent=GREEN,
    )

    # Auth Relationships (all labeled!)
    dashed_arrow(drawing, [(286, 300), (306, 300)], TEAL, 2, "<<uses>>", (272, 275))
    dashed_arrow(drawing, [(540, 300), (606, 300)], BLUE, 2, "<<calls>>", (546, 275))
    dashed_arrow(drawing, [(864, 300), (882, 300)], RED, 2)
    dashed_arrow(drawing, [(1118, 300), (1186, 300)], AMBER, 2, "<<uses>>", (1126, 275))
    dashed_arrow(drawing, [(1410, 470), (1410, 435)], AMBER, 2, "<<reads>>", (1420, 444))
    dashed_arrow(drawing, [(1634, 310), (1702, 310)], GREEN, 2, "<<manages>>", (1634, 286))
    dashed_arrow(drawing, [(1634, 380), (1665, 380), (1665, 595), (1702, 595)], GREEN, 2)
    composition_arrow(drawing, (1925, 435), (1925, 505), GREEN, 2)
    drawing.text((1936, 448), "1", font=font(13, True), fill=GREEN)
    drawing.text((1936, 476), "0..* (cascade)", font=font(13, True), fill=GREEN)
    dashed_arrow(drawing, [(286, 520), (306, 520)], TEAL, 2)
    dashed_arrow(drawing, [(735, 405), (735, 435)], TEAL, 2)
    dashed_arrow(drawing, [(1000, 405), (1000, 435)], BLUE, 2)

    # Bottom Panel: Scheduling Domain, Services & Persistence
    uml_class_box(
        drawing, (55, 880, 445, 1110), "BusinessAPIRouters",
        ["- guard: authorize_api_mutations"],
        ["+ manage_entities() [admin]", "+ generate_or_edit() [admin]", "+ get_dashboard_or_timetable() [auth]", "+ export_csv_pdf() [auth]"],
        stereotype="router", accent=BLUE,
    )
    uml_class_box(
        drawing, (545, 880, 965, 1110), "TimetableService",
        ["- db: Session", "- event_bus: EventBus"],
        ["+ generate_and_save(req): TimetableVersion", "+ validate_version(id): ValidationResult", "+ approve_version(id): TimetableVersion", "+ restore_version(id): TimetableVersion"],
        stereotype="service", accent=TEAL,
    )
    uml_class_box(
        drawing, (1065, 880, 1515, 1110), "CPSATScheduler",
        ["- strategy: SchedulingStrategy", "- scorer: QualityScorer"],
        ["+ generate(problem, strategy): ScheduleResult", "+ add_hard_constraints_c1_c6(): None", "+ optimize_soft_objectives(): None"],
        stereotype="scheduler", accent=BLUE,
    )
    uml_class_box(
        drawing, (1615, 880, 2140, 1110), "ConstraintValidator",
        ["- rules: list[ValidationRule] (C1..C6)"],
        ["+ validate(entries, context): ValidationResult", "+ check_half_open_overlap(s1, t1, s2, t2): bool"],
        stereotype="validator", accent=GREEN,
    )

    uml_class_box(
        drawing, (545, 1210, 965, 1485), "TimetableVersion",
        ["+ id: int <<PK>>", "+ name: str", "+ status: str", "+ strategy: str", "+ quality_score: float", "+ conflict_count: int", "+ is_active: bool", "+ is_approved: bool"],
        ["+ entries: list[TimetableEntry]"],
        stereotype="entity", accent=TEAL,
    )
    uml_class_box(
        drawing, (1065, 1210, 1515, 1485), "TimetableEntry",
        ["+ id: int <<PK>>", "+ version_id: int <<FK>>", "+ course_id, instructor_id: int <<FK>>", "+ classroom_id, section_id: int <<FK>>", "+ day, start_time, end_time: str", "+ is_manual_override: bool"],
        ["+ overlaps(other: TimetableEntry): bool"],
        stereotype="entity", accent=BLUE,
    )
    uml_class_box(
        drawing, (1615, 1210, 2140, 1485), "AITimetableAssistant",
        ["- adapter: AIProviderAdapter", "- validator: ConstraintValidator"],
        ["+ propose_action(prompt: str): AIActionPayload", "+ apply_confirmed_action(id: str): Result"],
        stereotype="service", accent=AMBER,
    )

    # Bottom panel relationships (all labeled with stereotypes/cardinalities!)
    dashed_arrow(drawing, [(445, 995), (545, 995)], BLUE, 2, "<<calls>>", (462, 972))
    dashed_arrow(drawing, [(965, 995), (1065, 995)], TEAL, 2, "<<uses>>", (985, 972))
    dashed_arrow(drawing, [(1515, 995), (1615, 995)], GREEN, 2, "<<validates>>", (1525, 972))
    dashed_arrow(drawing, [(755, 1110), (755, 1210)], TEAL, 2, "<<manages>>", (765, 1152))
    composition_arrow(drawing, (965, 1345), (1065, 1345), TEAL, 2)
    drawing.text((990, 1320), "1", font=font(13, True), fill=TEAL)
    drawing.text((1025, 1320), "0..*", font=font(13, True), fill=TEAL)
    dashed_arrow(drawing, [(1878, 1210), (1878, 1110)], AMBER, 2, "<<validates via>>", (1888, 1152))

    image.save(OUT_DIR / "class_diagram.png")


def draw_entity(
    drawing: ImageDraw.ImageDraw,
    bounds: tuple[int, int, int, int],
    name: str,
    fields: list[str],
    accent: str = BLUE,
) -> None:
    card(drawing, bounds, name, fields, accent, WHITE, line_size=13)


def make_er_diagram() -> None:
    image, drawing = canvas(
        1680,
        "Database Entity Relationship Diagram",
        "SQLAlchemy schema with Crow's Foot (|| --- <o) cardinality notation, foreign keys, and snapshot notes",
    )
    # Cleaner 3x4 grid that eliminates tangled routing
    columns = [55, 765, 1475]
    rows = [142, 435, 728, 1021]
    width, height = 640, 240
    entities = [
        ("student_sections", ["PK id", "UNIQUE code", "name, department, semester", "student_count, created_at"], BLUE),
        ("courses", ["PK id, UNIQUE course_code", "title, credit_hours", "weekly_sessions, session_duration_minutes", "is_lab, required_room_type", "FK instructor_id, FK section_id"], TEAL),
        ("instructors", ["PK id", "UNIQUE employee_code", "UNIQUE nullable email", "name, department, max_daily_hours"], BLUE),
        ("classrooms", ["PK id", "UNIQUE room_number", "building, capacity, room_type", "is_available, created_at"], BLUE),
        ("timetable_entries", ["PK id, FK version_id (cascade)", "FK course_id, instructor_id, classroom_id, section_id", "session_number, is_manual_override, notes", "day, start_time, end_time (denormalized snapshot;", "no FK to time_slots for version immutability)"], GREEN),
        ("instructor_availability", ["PK id", "FK instructor_id -> instructors.id", "FK time_slot_id -> time_slots.id", "is_available, is_preferred", "UNIQUE (instructor_id, time_slot_id)"], TEAL),
        ("timetable_versions", ["PK id, name, description", "status, strategy, solver_status", "solve_time_ms, quality_score, baseline_score", "conflict_count, is_active, is_approved"], GREEN),
        ("time_slots", ["PK id", "day, start_time, end_time", "label, is_break, slot_order", "UNIQUE (day, start_time, end_time)"], TEAL),
        ("application_settings", ["PK id", "UNIQUE key", "value, description, updated_at", "(Standalone config table; no FK to users)"], MUTED),
        ("users", ["PK id", "UNIQUE email, name", "PBKDF2 password_hash", "role CHECK: admin | viewer", "is_active, created_at"], BLUE),
        ("auth_sessions", ["PK id", "FK user_id -> users.id (cascade)", "UNIQUE SHA-256 token_hash", "expires_at, created_at"], GREEN),
        ("activity_logs", ["PK id", "event_type, message", "severity, created_at", "(Standalone audit log; no FK to users)"], MUTED),
    ]

    placements = [
        ("student_sections", 0, 0), ("courses", 1, 0), ("instructors", 2, 0),
        ("classrooms", 0, 1), ("timetable_entries", 1, 1), ("instructor_availability", 2, 1),
        ("timetable_versions", 0, 2), ("time_slots", 1, 2), ("application_settings", 2, 2),
        ("users", 0, 3), ("auth_sessions", 1, 3), ("activity_logs", 2, 3),
    ]
    anchors: dict[str, tuple[int, int, int, int]] = {}
    by_name = {name: (fields, accent) for name, fields, accent in entities}
    for name, column, row in placements:
        x, y = columns[column], rows[row]
        anchors[name] = (x, y, x + width, y + height)

    def box_center(box: tuple[int, int, int, int]) -> tuple[int, int]:
        return ((box[0] + box[2]) // 2, (box[1] + box[3]) // 2)

    ss = anchors["student_sections"]
    co = anchors["courses"]
    ins = anchors["instructors"]
    cl = anchors["classrooms"]
    te = anchors["timetable_entries"]
    ia = anchors["instructor_availability"]
    tv = anchors["timetable_versions"]
    ts = anchors["time_slots"]
    us = anchors["users"]
    aus = anchors["auth_sessions"]

    # 1. student_sections (0,0) 1 -> N courses (1,0): straight horizontal
    crows_foot_connector(drawing, [(ss[2], box_center(ss)[1]), (co[0], box_center(co)[1])], BLUE, 2)
    # 2. instructors (2,0) 1 -> N courses (1,0): straight horizontal
    crows_foot_connector(drawing, [(ins[0], box_center(ins)[1]), (co[2], box_center(co)[1])], BLUE, 2)
    # 3. courses (1,0) 1 -> N timetable_entries (1,1): straight vertical
    crows_foot_connector(drawing, [(box_center(co)[0], co[3]), (box_center(te)[0], te[1])], TEAL, 2)
    # 4. student_sections (0,0) 1 -> N timetable_entries (1,1): clean gutter route into top-left of te
    crows_foot_connector(drawing, [(box_center(ss)[0], ss[3]), (box_center(ss)[0], 410), (te[0] + 120, 410), (te[0] + 120, te[1])], BLUE, 2)
    # 5. instructors (2,0) 1 -> N timetable_entries (1,1): clean gutter route into top-right of te
    crows_foot_connector(drawing, [(box_center(ins)[0] - 80, ins[3]), (box_center(ins)[0] - 80, 410), (te[2] - 120, 410), (te[2] - 120, te[1])], BLUE, 2)
    # 6. classrooms (0,1) 1 -> N timetable_entries (1,1): straight horizontal
    crows_foot_connector(drawing, [(cl[2], box_center(cl)[1]), (te[0], box_center(te)[1])], BLUE, 2)
    # 7. timetable_versions (0,2) 1 -> N timetable_entries (1,1): clean 1-bend into bottom-left of te
    crows_foot_connector(drawing, [(box_center(tv)[0], tv[1]), (box_center(tv)[0], 702), (te[0] + 120, 702), (te[0] + 120, te[3])], GREEN, 2)
    # 8. instructors (2,0) 1 -> N instructor_availability (2,1): straight vertical
    crows_foot_connector(drawing, [(box_center(ins)[0] + 80, ins[3]), (box_center(ia)[0] + 80, ia[1])], TEAL, 2)
    # 9. time_slots (1,2) 1 -> N instructor_availability (2,1): clean 1-bend into bottom of ia
    crows_foot_connector(drawing, [(box_center(ts)[0], ts[1]), (box_center(ts)[0], 702), (box_center(ia)[0], 702), (box_center(ia)[0], ia[3])], TEAL, 2)
    # 10. users (0,3) 1 -> N auth_sessions (1,3): straight horizontal
    crows_foot_connector(drawing, [(us[2], box_center(us)[1]), (aus[0], box_center(aus)[1])], GREEN, 2)

    # Draw entity cards on top of connectors
    for name, column, row in placements:
        x, y = columns[column], rows[row]
        fields, accent = by_name[name]
        draw_entity(drawing, (x, y, x + width, y + height), name, fields, accent)

    relationships = [
        ("student_sections ||--o< courses",),
        ("instructors ||--o< courses",),
        ("courses ||--o< timetable_entries",),
        ("instructors ||--o< timetable_entries",),
        ("classrooms ||--o< timetable_entries",),
        ("student_sections ||--o< timetable_entries",),
        ("timetable_versions ||--o< timetable_entries (cascade)",),
        ("instructors ||--o< instructor_availability",),
        ("time_slots ||--o< instructor_availability",),
        ("users ||--o< auth_sessions (cascade)",),
    ]

    panel(drawing, (55, 1300, 2115, 1645), "Crow's Foot Legend & Relationships (|| = exactly one, o< = zero or many)", WHITE)
    relation_font = font(14)
    for index, (label,) in enumerate(relationships):
        column, row = index % 2, index // 2
        x = 82 + column * 1010
        y = 1354 + row * 40
        drawing.text((x, y), f"• {label}", font=relation_font, fill=INK)
    drawing.text(
        (82, 1570),
        "Notes: (1) SQLite PRAGMA foreign_keys=ON. (2) timetable_entries stores day/start_time/end_time snapshot (no time_slots FK). (3) application_settings & activity_logs have no user FK.",
        font=font(13),
        fill=MUTED,
    )
    image.save(OUT_DIR / "er_diagram.png")


def make_use_case_diagram() -> None:
    image, drawing = canvas(
        1420,
        "Role-Based Use Case Diagram",
        "Standard UML Use Case notation: solid association lines, actor generalization (hollow triangle), and <<include>> dependencies",
    )
    boundary = (240, 150, 1840, 1365)
    drawing.rounded_rectangle(boundary, radius=18, fill=WHITE, outline=BLUE, width=3)
    drawing.text((275, 168), "Smart University Timetable Generator", font=font(20, True), fill=BLUE)
    actor(drawing, 120, 345, "Visitor")
    actor(drawing, 120, 770, "Student / Teacher\nViewer")
    actor(drawing, 2030, 620, "Academic\nAdministrator")

    use_cases = [
        ("Sign in", 540, 260, "Sign in with email and password", PALE_BLUE, BLUE),
        ("Sign up", 540, 370, "Sign up (viewer account only)", PALE_TEAL, TEAL),
        ("Sign out", 540, 505, "Sign out and revoke session", WHITE, LINE),
        ("Dashboard", 540, 635, "View dashboard", PALE_TEAL, TEAL),
        ("Timetable", 540, 755, "View and filter weekly timetable", PALE_TEAL, TEAL),
        ("Conflicts", 540, 875, "Review published conflict report", PALE_TEAL, TEAL),
        ("Export", 540, 995, "Download authenticated CSV / PDF", PALE_TEAL, TEAL),
        ("Academic data", 1420, 270, "Manage academic data and time slots", PALE_BLUE, BLUE),
        ("Generate", 1420, 395, "Generate timetable (OR-Tools CP-SAT)", PALE_BLUE, BLUE),
        ("Edit/validate", 1420, 520, "Edit and independently validate (C1-C6)", PALE_BLUE, BLUE),
        ("Approve/restore", 1420, 645, "Approve and restore versions", PALE_BLUE, BLUE),
        ("Configuration", 1420, 770, "Configure settings and demo data", PALE_BLUE, BLUE),
        ("AI assistant", 1420, 895, "Use AI timetable assistant", PALE_AMBER, AMBER),
    ]
    bounds: dict[str, tuple[int, int, int, int]] = {}
    for key, cx, cy, title, fill, accent in use_cases:
        box = (cx - 210, cy - 38, cx + 210, cy + 38)
        drawing.ellipse(box, fill=fill, outline=accent, width=2)
        centered_text(drawing, box, title, font(15, True))
        bounds[key] = box

    # Standard UML associations: plain solid lines (NO arrowheads!)
    drawing.line((175, 325, bounds["Sign in"][0], 260), fill=BLUE, width=2)
    drawing.line((175, 345, bounds["Sign up"][0], 370), fill=TEAL, width=2)

    # Viewer plain solid association bus
    viewer_bus_x = 290
    drawing.line((175, 770, viewer_bus_x, 770), fill=TEAL, width=2)
    drawing.line((viewer_bus_x, 270, viewer_bus_x, 995), fill=TEAL, width=2)
    drawing.line((viewer_bus_x, 270, bounds["Sign in"][0], 270), fill=TEAL, width=2)
    for key, cy in [("Sign out", 505), ("Dashboard", 635), ("Timetable", 755), ("Conflicts", 875), ("Export", 995)]:
        drawing.line((viewer_bus_x, cy, bounds[key][0], cy), fill=TEAL, width=2)

    # Admin plain solid association bus for its 6 admin-only use cases
    admin_bus_x = 1715
    drawing.line((1975, 620, admin_bus_x, 620), fill=BLUE, width=2)
    drawing.line((admin_bus_x, 270, admin_bus_x, 895), fill=BLUE, width=2)
    for key, cy in [
        ("Academic data", 270),
        ("Generate", 395),
        ("Edit/validate", 520),
        ("Approve/restore", 645),
        ("Configuration", 770),
        ("AI assistant", 895),
    ]:
        drawing.line((admin_bus_x, cy, bounds[key][2], cy), fill=BLUE, width=2)

    # Standard UML Actor Generalization: Academic Administrator --|> Student / Teacher Viewer
    # Routed cleanly along the bottom outer margin (y=1388) so it never crosses any use case
    gen_points = [(2030, 742), (2030, 1388), (120, 1388), (120, 890)]
    for a, b in zip(gen_points[:-1], gen_points[1:]):
        drawing.line((*a, *b), fill=BLUE, width=2)
    # Hollow triangle pointing up to Student / Teacher Viewer
    drawing.polygon([(120, 890), (108, 912), (132, 912)], fill=BACKGROUND, outline=BLUE, width=2)
    drawing.text((870, 1394), "<<generalization>> Academic Administrator inherits all Viewer capabilities", font=font(13, True), fill=BLUE)

    # <<include>> relationship: Use AI timetable assistant ..> Edit and independently validate (C1-C6)
    ai_box = bounds["AI assistant"]
    val_box = bounds["Edit/validate"]
    dashed_arrow(
        drawing,
        [(ai_box[0], 895), (1080, 895), (1080, 520), (val_box[0], 520)],
        color=AMBER,
        width=2,
        label="<<include>>",
        label_pos=(980, 695),
    )

    card(drawing, (280, 1075, 1170, 1300), "Every protected business API request", [
        "Admin and viewer must have an active bearer session.",
        "Viewers can read dashboards, schedules, time slots and exports.",
        "Every create, edit, approval, AI action, and settings write requires admin.",
        "A viewer write request returns HTTP 403; browser page guards are additional protection.",
    ], RED, PALE_RED, line_size=14)
    card(drawing, (1210, 1075, 1790, 1300), "First-run admin setup", [
        "Configured initial admin account (INITIAL_ADMIN_EMAIL)",
        "Never created via public sign-up (always role=viewer)",
        "Change sample passwords before sharing",
    ], AMBER, PALE_AMBER, line_size=14)
    drawing.text((280, 1325), "Students and teachers can register as viewers. The requested role is fixed server-side to viewer.", font=font(15, True), fill=TEAL)
    image.save(OUT_DIR / "use_case_diagram.png")


def rounded_flow_box(
    drawing: ImageDraw.ImageDraw,
    bounds: tuple[int, int, int, int],
    text: str,
    fill: str = WHITE,
    outline: str = BLUE,
) -> None:
    drawing.rounded_rectangle(bounds, radius=15, fill=fill, outline=outline, width=2)
    centered_text(drawing, bounds, text, font(15, True), INK)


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
    centered_text(drawing, (x - width // 3, y - height // 3, x + width // 3, y + height // 3), text, font(15, True))


def make_application_flowchart() -> None:
    image, drawing = canvas(
        2450,
        "Application Authentication and Scheduling Flow",
        "First-run setup, viewer-only sign-up & shared session creation, multi-request session loop, C1-C6 conflict handling, and sign-out",
    )
    center = 1100
    rounded_flow_box(drawing, (center - 200, 145, center + 200, 210), "START — Launch application", BLUE, BLUE)
    centered_text(drawing, (center - 190, 152, center + 190, 202), "START — Launch application", font(16, True), WHITE)
    arrow(drawing, (center, 210), (center, 265))

    rounded_flow_box(drawing, (center - 300, 265, center + 300, 345), "Initialize database; preserve existing schedules\nCreate missing configured example accounts", PALE_BLUE, BLUE)
    arrow(drawing, (center, 345), (center, 405))

    diamond(drawing, (center, 470), 340, 120, "Sign-up or sign-in?")
    left_x = 560
    right_x = 1640
    polyline_arrow(drawing, [(center - 170, 470), (left_x, 470), (left_x, 530)], TEAL)
    polyline_arrow(drawing, [(center + 170, 470), (right_x, 470), (right_x, 530)], BLUE)
    drawing.text((710, 442), "SIGN UP", font=font(14, True), fill=TEAL)
    drawing.text((1410, 442), "SIGN IN", font=font(14, True), fill=BLUE)

    # Sign up: validate BEFORE checking email; assign role=viewer ONLY after email check passes
    rounded_flow_box(drawing, (left_x - 270, 530, left_x + 270, 625), "Validate name, email and >= 12-character password", PALE_TEAL, TEAL)
    rounded_flow_box(drawing, (right_x - 270, 530, right_x + 270, 625), "Look up account and verify salted PBKDF2 password\nReject inactive accounts and invalid passwords", PALE_BLUE, BLUE)

    arrow(drawing, (left_x, 625), (left_x, 685), TEAL)
    diamond(drawing, (left_x, 748), 320, 120, "Email already registered?")
    arrow(drawing, (left_x, 808), (left_x, 865), TEAL)
    drawing.text((left_x + 14, 822), "NO", font=font(14, True), fill=TEAL)
    rounded_flow_box(drawing, (left_x - 250, 865, left_x + 250, 945), "Create viewer account (always role=viewer)", PALE_GREEN, GREEN)

    arrow(drawing, (left_x - 160, 748), (305, 748), RED)
    drawing.text((335, 720), "YES", font=font(14, True), fill=RED)
    rounded_flow_box(drawing, (75, 708, 305, 788), "409 — email exists", PALE_RED, RED)

    arrow(drawing, (right_x, 625), (right_x, 685), BLUE)
    diamond(drawing, (right_x, 748), 320, 120, "Credentials valid?")
    drawing.text((right_x + 14, 822), "YES", font=font(14, True), fill=BLUE)
    arrow(drawing, (right_x + 160, 748), (1895, 748), RED)
    drawing.text((1830, 720), "NO", font=font(14, True), fill=RED)
    rounded_flow_box(drawing, (1895, 708, 2125, 788), "401 — sign-in error", PALE_RED, RED)

    # Shared session creation step for BOTH Sign Up and Sign In!
    drawing.line((left_x, 945, left_x, 995), fill=GREEN, width=3)
    drawing.line((right_x, 808, right_x, 995), fill=GREEN, width=3)
    drawing.line((left_x, 995, right_x, 995), fill=GREEN, width=3)
    arrow(drawing, (center, 995), (center, 1045), GREEN)
    rounded_flow_box(drawing, (center - 280, 1045, center + 280, 1125), "Create random 12-hour bearer session\nStore token SHA-256 digest in SQLite", PALE_GREEN, GREEN)
    arrow(drawing, (center, 1125), (center, 1180), GREEN)

    # Request loop target
    rounded_flow_box(drawing, (center - 300, 1180, center + 300, 1255), "Authenticate bearer session; load stored user role", PALE_BLUE, BLUE)
    arrow(drawing, (center, 1255), (center, 1315))
    diamond(drawing, (center, 1380), 340, 120, "Role = admin?")

    polyline_arrow(drawing, [(center - 170, 1380), (left_x, 1380), (left_x, 1440)], TEAL)
    polyline_arrow(drawing, [(center + 170, 1380), (right_x, 1380), (right_x, 1440)], BLUE)
    drawing.text((710, 1352), "VIEWER", font=font(14, True), fill=TEAL)
    drawing.text((1410, 1352), "ADMIN", font=font(14, True), fill=BLUE)

    rounded_flow_box(drawing, (left_x - 280, 1440, left_x + 280, 1535), "Read dashboard, published timetables,\nconflict reports and CSV/PDF exports", PALE_TEAL, TEAL)
    rounded_flow_box(drawing, (right_x - 280, 1440, right_x + 280, 1535), "Manage academic data, generate or edit schedule\nRun OR-Tools CP-SAT & C1-C6 validator", PALE_BLUE, BLUE)

    # Viewer branch -> write check -> 403 merges back into response flow (no dead end!)
    arrow(drawing, (left_x, 1535), (left_x, 1595), TEAL)
    diamond(drawing, (left_x, 1660), 340, 120, "Viewer tries a write request?")
    arrow(drawing, (left_x + 170, 1660), (835, 1660), RED)
    drawing.text((755, 1632), "YES", font=font(14, True), fill=RED)
    rounded_flow_box(drawing, (835, 1618, 1085, 1702), "403 Forbidden\nNo data changed", PALE_RED, RED)

    # Admin branch -> Feasibility/Validation decision diamond!
    arrow(drawing, (right_x, 1535), (right_x, 1595), BLUE)
    diamond(drawing, (right_x, 1660), 340, 120, "Feasible & C1-C6 valid?")
    arrow(drawing, (right_x, 1720), (right_x, 1795), GREEN)
    drawing.text((right_x + 14, 1742), "YES", font=font(14, True), fill=GREEN)
    rounded_flow_box(drawing, (right_x - 220, 1795, right_x + 220, 1875), "Save validated timetable version\n(allow approval)", PALE_GREEN, GREEN)

    arrow(drawing, (right_x - 170, 1660), (1385, 1660), RED)
    drawing.text((1415, 1632), "NO", font=font(14, True), fill=RED)
    rounded_flow_box(drawing, (1120, 1615, 1385, 1705), "Show infeasibility / conflict\ndetails; block approval", PALE_RED, RED)

    # Merge all paths into Read response / View / Export
    merge_y = 1930
    drawing.line((left_x, 1720, left_x, merge_y), fill=GREEN, width=3)
    drawing.text((left_x + 14, 1742), "NO", font=font(14, True), fill=GREEN)
    drawing.line((960, 1702, 960, merge_y), fill=RED, width=3)
    drawing.line((1252, 1705, 1252, merge_y), fill=RED, width=3)
    drawing.line((right_x, 1875, right_x, merge_y), fill=GREEN, width=3)
    drawing.line((left_x, merge_y, right_x, merge_y), fill=LINE, width=3)
    arrow(drawing, (center, merge_y), (center, 1985), BLUE)

    rounded_flow_box(drawing, (center - 280, 1985, center + 280, 2060), "Read response, view or export timetable", PALE_BLUE, BLUE)
    arrow(drawing, (center, 2060), (center, 2110), BLUE)

    # Multi-request session loop!
    diamond(drawing, (center, 2175), 360, 120, "Continue session or sign out?")
    # Loop back on left outer channel to Authenticate bearer session
    polyline_arrow(
        drawing,
        [(center - 180, 2175), (80, 2175), (80, 1218), (center - 300, 1218)],
        TEAL,
        3,
    )
    drawing.text((115, 2145), "ANOTHER REQUEST (reuse active session)", font=font(14, True), fill=TEAL)

    arrow(drawing, (center, 2235), (center, 2290), BLUE)
    drawing.text((center + 14, 2248), "SIGN OUT", font=font(14, True), fill=BLUE)
    rounded_flow_box(drawing, (center - 240, 2290, center + 240, 2360), "Sign out: revoke active session", PALE_BLUE, BLUE)
    arrow(drawing, (center, 2360), (center, 2395), BLUE)
    rounded_flow_box(drawing, (center - 140, 2395, center + 140, 2440), "END", GREEN, GREEN)
    centered_text(drawing, (center - 130, 2398, center + 130, 2436), "END", font(16, True), WHITE)

    image.save(OUT_DIR / "application_flowchart.png")


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    make_class_diagram()
    make_er_diagram()
    make_use_case_diagram()
    make_application_flowchart()
    print("Generated four authentication-aware project diagrams in:", OUT_DIR)
