"""
API v1 Router - Combines all v1 endpoints.
"""
from app.core.config import settings

from fastapi import APIRouter

from app.api.v1 import auth, users, grades, homework, schedule, sanctions, notifications, audit

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(grades.router)
api_router.include_router(homework.router)
api_router.include_router(schedule.router)
api_router.include_router(sanctions.router)
api_router.include_router(notifications.router)
api_router.include_router(audit.router)

#health check
@api_router.get("/health")
async def health_check():
    return {
        "status": "ok",
        "version": settings.APP_VERSION,
    }