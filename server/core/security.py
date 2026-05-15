import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Security, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.security.api_key import APIKeyHeader
from jose import jwt, JWTError
from sqlalchemy.orm import Session

from server.core.config import settings
from server.core.database import get_db
from server.models.users import User

# ── API Key Security ─────────────────────────────────────────────────────────
api_key_header = APIKeyHeader(name=settings.API_KEY_NAME, auto_error=False)

async def get_api_key(
    api_key_header: str = Security(api_key_header),
):
    """
    Dependency kiểm tra API Key từ Header X-API-Key.
    Dùng cho n8n và các script automation.
    """
    if api_key_header == settings.N8N_API_KEY:
        return api_key_header
    
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Could not validate credentials - Invalid API Key",
    )

# ── JWT Security ─────────────────────────────────────────────────────────────
bearer = HTTPBearer(auto_error=False)
SECRET_KEY = settings.SECRET_KEY
ALGORITHM = getattr(settings, "ALGORITHM", "HS256")
TOKEN_EXP_HOURS = 8

def create_token(payload: dict, expires_hours: int = TOKEN_EXP_HOURS) -> str:
    data = payload.copy()
    data["exp"] = datetime.now(timezone.utc) + timedelta(hours=expires_hours)
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, 
            detail="Token không hợp lệ hoặc đã hết hạn"
        )

async def require_admin(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    """
    Dependency bắt buộc người dùng phải có quyền Admin.
    Dùng cho các router /admin/*.
    """
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Yêu cầu xác thực. Vui lòng đăng nhập.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = verify_token(credentials.credentials)
    user_id_str = payload.get("sub")
    if not user_id_str:
        raise HTTPException(status_code=401, detail="Token không hợp lệ")

    try:
        user_id = uuid.UUID(user_id_str)
        user = db.query(User).filter(User.id == user_id).first()
    except Exception:
        user = None

    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Tài khoản đã bị khóa")
        
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn không có quyền truy cập chức năng này. Yêu cầu quyền Admin."
        )

    return user
