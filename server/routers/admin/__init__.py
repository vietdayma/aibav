"""
Admin Router Package — Gom tất cả sub-routers vào một router duy nhất.

Bảo mật:
  - Tất cả /admin/* endpoint đều yêu cầu Bearer JWT hợp lệ + role == "admin".
  - Guard được inject toàn cục qua `dependencies=[Depends(require_admin)]`.
  - Từng endpoint KHÔNG cần tự khai báo lại dependency.
"""
from fastapi import APIRouter, Depends
from server.core.security import require_admin

from .user_router import router as user_router
from .event_router import router as event_router
from .scholarship_router import router as scholarship_router
from .overview_router import router as overview_router
from .agent_router import router as agent_router
from .data_router import router as data_router
from .settings_router import router as settings_router

# Global guard: mọi request đến /admin/* đều phải pass require_admin.
# Nếu không có token hoặc role != admin → 401/403 tự động.
router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_admin)],
)

router.include_router(user_router)
router.include_router(event_router)
router.include_router(scholarship_router)
router.include_router(overview_router)
router.include_router(agent_router)
router.include_router(data_router)
router.include_router(settings_router)
