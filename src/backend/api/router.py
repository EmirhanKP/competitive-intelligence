"""Main API router — includes all sub-routers."""

from fastapi import APIRouter

from api.audit_log import router as audit_log_router
from api.auth import router as auth_router
from api.competitors import router as competitors_router
from api.health import router as health_router
from api.settings_routes import router as settings_router
from api.signals import router as signals_router
from api.weekly import router as weekly_router

api_router = APIRouter()

api_router.include_router(health_router, tags=["health"])
api_router.include_router(signals_router, prefix="/signals", tags=["signals"])
api_router.include_router(competitors_router, prefix="/competitors", tags=["competitors"])
api_router.include_router(weekly_router, prefix="/weekly", tags=["weekly"])
api_router.include_router(settings_router, prefix="/settings", tags=["settings"])
api_router.include_router(audit_log_router, prefix="/audit-log", tags=["audit-log"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
