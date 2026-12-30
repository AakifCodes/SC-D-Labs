"""Password hashing, demo-account provisioning, and revocable login sessions."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.user import AuthSession, User

PASSWORD_HASH_ITERATIONS = 600_000
SESSION_DURATION = timedelta(hours=12)


def hash_password(password: str) -> str:
    """Hash a password using salted PBKDF2-HMAC-SHA256."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    return f"pbkdf2_sha256${PASSWORD_HASH_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded_hash: str) -> bool:
    """Verify a PBKDF2 password hash without timing-sensitive comparisons."""
    try:
        algorithm, iterations, salt_hex, digest_hex = encoded_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        calculated = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(calculated.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def provision_demo_accounts(db: Session) -> None:
    """Create configurable example accounts once without replacing existing users."""
    settings = get_settings()
    accounts = (
        (settings.initial_admin_email, settings.initial_admin_password, "Schedule Administrator", "admin"),
        (settings.initial_viewer_email, settings.initial_viewer_password, "Timetable Viewer", "viewer"),
    )
    normalized_emails = [email.strip().lower() for email, _, _, _ in accounts]
    if normalized_emails[0] == normalized_emails[1]:
        raise ValueError("INITIAL_ADMIN_EMAIL and INITIAL_VIEWER_EMAIL must be different.")

    for (email, password, name, role), normalized_email in zip(accounts, normalized_emails):
        existing = db.scalar(select(User).where(User.email == normalized_email))
        if existing:
            continue
        db.add(
            User(
                name=name,
                email=normalized_email,
                password_hash=hash_password(password),
                role=role,
            )
        )
    db.commit()


def create_session(db: Session, user: User) -> tuple[str, datetime]:
    """Issue a random browser token; store only its SHA-256 digest."""
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(UTC) + SESSION_DURATION
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=hashlib.sha256(token.encode("ascii")).hexdigest(),
            expires_at=expires_at,
        )
    )
    db.commit()
    return token, expires_at


def session_token_hash(token: str) -> str:
    """Convert a bearer token into its indexed, one-way database lookup key."""
    if not token.isascii() or not 32 <= len(token) <= 256:
        raise ValueError("Invalid bearer token.")
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def is_expired(expires_at: datetime) -> bool:
    """Compare UTC datetimes correctly for both SQLite and server-side drivers."""
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at <= datetime.now(UTC)
