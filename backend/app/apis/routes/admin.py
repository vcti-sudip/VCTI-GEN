from fastapi import APIRouter, Depends

from app.apis.dependencies import require_admin
from app.databases.auth_repository import dashboard_stats, list_users

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users")
def users(_: dict = Depends(require_admin)):
    return {"users": list_users()}


@router.get("/stats")
def stats(_: dict = Depends(require_admin)):
    return dashboard_stats()
