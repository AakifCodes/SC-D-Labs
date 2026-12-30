"""API router package."""
from fastapi import APIRouter
from fastapi import Depends

from app.api.routes_auth import authorize_api_mutations
from app.api.routes_ai import router as ai_router
from app.api.routes_dashboard import router as dashboard_router
from app.api.routes_entities import router as entities_router
from app.api.routes_settings import router as settings_router
from app.api.routes_timetable import router as timetable_router

api_router = APIRouter(prefix="/api", dependencies=[Depends(authorize_api_mutations)])
api_router.include_router(dashboard_router)
api_router.include_router(entities_router)
api_router.include_router(timetable_router)
api_router.include_router(ai_router)
api_router.include_router(settings_router)
