"""Public sign-in/sign-up and authenticated account-session endpoints."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.user import AuthSession, User
from app.schemas.auth import SessionResponse, SignInRequest, SignUpRequest, UserResponse
from app.services.auth_service import (
    create_session,
    hash_password,
    is_expired,
    session_token_hash,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in to continue.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        token_hash = session_token_hash(credentials.credentials)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session is invalid. Sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    session = db.scalar(
        select(AuthSession)
        .where(AuthSession.token_hash == token_hash)
    )
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session is invalid. Sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if is_expired(session.expires_at):
        db.delete(session)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session has expired. Sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.get(User, session.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This account is unavailable. Sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def authorize_api_mutations(
    request: Request,
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    is_write = request.method not in {"GET", "HEAD", "OPTIONS"}
    if user.role != "admin":
        if is_write:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only administrators can change timetable data.",
            )
        viewer_read_paths = (
            "/api/dashboard",
            "/api/health",
            "/api/time-slots",
            "/api/timetable/",
        )
        if not any(request.url.path.startswith(path) for path in viewer_read_paths):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Viewer accounts can only read dashboards, schedules, and time slots.",
            )
    return user


@router.post("/signup", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def sign_up(
    payload: SignUpRequest,
    db: Annotated[Session, Depends(get_db)],
) -> SessionResponse:
    existing = db.scalar(select(User.id).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="viewer",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.") from None
    db.refresh(user)

    token, expires_at = create_session(db, user)
    return SessionResponse(
        access_token=token,
        expires_at=expires_at,
        user=UserResponse.from_user(user),
    )


@router.post("/login", response_model=SessionResponse)
def sign_in(
    payload: SignInRequest,
    db: Annotated[Session, Depends(get_db)],
) -> SessionResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token, expires_at = create_session(db, user)
    return SessionResponse(
        access_token=token,
        expires_at=expires_at,
        user=UserResponse.from_user(user),
    )


@router.get("/me", response_model=UserResponse)
def get_account(user: Annotated[User, Depends(get_current_user)]) -> UserResponse:
    return UserResponse.from_user(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def sign_out(
    user: Annotated[User, Depends(get_current_user)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    if credentials is not None:
        session = db.scalar(
            select(AuthSession).where(
                AuthSession.token_hash == session_token_hash(credentials.credentials),
                AuthSession.user_id == user.id,
            )
        )
        if session is not None:
            db.delete(session)
            db.commit()
