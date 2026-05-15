"""
Admin Settings Router
Endpoints: /admin/settings
"""
from fastapi import APIRouter

router = APIRouter(tags=["Admin — Settings"])


@router.get("/settings")
def get_settings():
    """Trả về cấu hình hệ thống (non-sensitive fields only)."""
    from server.core.config import settings as cfg
    return {
        "project_name": cfg.PROJECT_NAME,
        "api_version": cfg.API_V1_STR,
        "environment": getattr(cfg, "ENVIRONMENT", "development"),
        "chroma_host": getattr(cfg, "CHROMA_HOST", "localhost"),
        "chroma_port": getattr(cfg, "CHROMA_PORT", 8005),
        "minio_endpoint": getattr(cfg, "MINIO_ENDPOINT", "localhost:9005"),
    }


@router.put("/settings")
def update_settings(data: dict):
    """
    Update system settings.
    NOTE: Hiện tại chỉ trả về echo — production cần persist vào DB/env.
    """
    return {"message": "Đã nhận cấu hình (chưa persist)", "received": data}
