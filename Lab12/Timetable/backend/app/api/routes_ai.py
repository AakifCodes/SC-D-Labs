"""AI Timetable Assistant endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai import AIProviderFactory, AITimetableAssistant
from app.core.config import get_settings
from app.database.session import get_db
from app.schemas import AIApplyRequest, AIRequest

router = APIRouter(prefix="/ai", tags=["AI Assistant"])


@router.get("/status")
def get_ai_status() -> dict:
    return AIProviderFactory.get_status(get_settings())


@router.post("/propose")
def propose_ai_action(payload: AIRequest, db: Session = Depends(get_db)) -> dict:
    return AITimetableAssistant(db).propose(payload.prompt, version_id=payload.version_id)


@router.post("/apply")
def apply_ai_action(payload: AIApplyRequest, db: Session = Depends(get_db)) -> dict:
    return AITimetableAssistant(db).apply_proposal(payload.proposal_id, confirmed=payload.confirmed)
