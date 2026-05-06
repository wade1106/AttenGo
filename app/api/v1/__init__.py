"""API v1 routes."""
from fastapi import APIRouter

from app.api.v1 import auth, webhook, attendance, knowledge, employees

router = APIRouter(prefix="/v1")

router.include_router(auth.router, prefix="/auth", tags=["auth"])
router.include_router(webhook.router, tags=["webhook"])
router.include_router(attendance.router, prefix="/attendance", tags=["attendance"])
router.include_router(knowledge.router, prefix="/knowledge", tags=["knowledge"])
router.include_router(employees.router, prefix="/employees", tags=["employees"])