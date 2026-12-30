"""Timetable generation, viewing, manual editing, validation, approval, and export routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.database.session import get_db
from app.repositories import SettingsRepository, TimetableRepository
from app.scheduler import StrategyFactory
from app.schemas import (
    GenerateTimetableRequest,
    TimetableEntryEditRequest,
    TimetableVersionDetailOut,
    TimetableVersionSummaryOut,
    ValidationReportOut,
)
from app.services.export_service import ExportService
from app.services.timetable_service import TimetableService

router = APIRouter(prefix="/timetable", tags=["Timetable"])


@router.get("/strategies")
def list_strategies() -> list[dict]:
    return StrategyFactory.list_strategies()


@router.get("/versions", response_model=list[TimetableVersionSummaryOut])
def list_versions(db: Session = Depends(get_db)):
    svc = TimetableService(db)
    versions = TimetableRepository(db).list_versions()
    result = []
    for v in versions:
        full = TimetableRepository(db).get_version_with_entries(v.id)
        result.append(svc.serialize_version_summary(full))
    return result


@router.get("/active")
def get_active_timetable(db: Session = Depends(get_db)):
    detail = TimetableService(db).get_active_version_detail()
    return detail or {"entries": [], "id": None, "status": "empty"}


@router.post("/generate", response_model=TimetableVersionDetailOut, status_code=status.HTTP_201_CREATED)
def generate_timetable(payload: GenerateTimetableRequest, db: Session = Depends(get_db)):
    return TimetableService(db).generate_and_save(
        name=payload.name,
        description=payload.description,
        strategy_name=payload.strategy,
        time_limit_seconds=payload.time_limit_seconds,
        compute_baseline=payload.compute_baseline,
    )


@router.get("/versions/{version_id}", response_model=TimetableVersionDetailOut)
def get_version(version_id: int, db: Session = Depends(get_db)):
    return TimetableService(db).get_version_detail(version_id)


@router.delete("/versions/{version_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_version(version_id: int, db: Session = Depends(get_db)):
    TimetableService(db).delete_version(version_id)


@router.post("/versions/{version_id}/validate", response_model=ValidationReportOut)
def validate_version(version_id: int, db: Session = Depends(get_db)):
    return TimetableService(db).validate_version(version_id).to_dict()


@router.post("/versions/{version_id}/approve", response_model=TimetableVersionDetailOut)
def approve_version(version_id: int, db: Session = Depends(get_db)):
    return TimetableService(db).approve_version(version_id)


@router.post("/versions/{version_id}/activate", response_model=TimetableVersionDetailOut)
def activate_version(version_id: int, db: Session = Depends(get_db)):
    return TimetableService(db).activate_version(version_id)


@router.put("/versions/{version_id}/entries/{entry_id}", response_model=TimetableVersionDetailOut)
def edit_timetable_entry(
    version_id: int,
    entry_id: int,
    payload: TimetableEntryEditRequest,
    db: Session = Depends(get_db),
):
    return TimetableService(db).update_entry(
        version_id=version_id,
        entry_id=entry_id,
        day=payload.day,
        start_time=payload.start_time,
        end_time=payload.end_time,
        classroom_id=payload.classroom_id,
        instructor_id=payload.instructor_id,
        notes=payload.notes,
    )


@router.get("/versions/{version_id}/export/csv")
def export_csv(version_id: int, db: Session = Depends(get_db)) -> Response:
    version = TimetableRepository(db).get_version_with_entries(version_id)
    if not version:
        raise NotFoundError("Timetable version", version_id)
    content = ExportService().export_csv(version)
    filename = f"timetable_v{version.id}.csv"
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/versions/{version_id}/export/pdf")
def export_pdf(version_id: int, db: Session = Depends(get_db)) -> Response:
    version = TimetableRepository(db).get_version_with_entries(version_id)
    if not version:
        raise NotFoundError("Timetable version", version_id)
    settings_repo = SettingsRepository(db)
    inst = settings_repo.get_by_key("institution_name")
    term = settings_repo.get_by_key("academic_term")
    pdf_bytes = ExportService().export_pdf(
        version,
        institution_name=inst.value if inst else "Smart University",
        academic_term=term.value if term else "Fall 2026",
    )
    filename = f"timetable_v{version.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
