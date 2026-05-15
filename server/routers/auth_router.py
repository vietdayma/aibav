"""
Auth Router — Login & token management
POST /api/v1/auth/login   → verify email + password, return JWT token + role
POST /api/v1/auth/logout  → invalidate session (client-side clear)
GET  /api/v1/auth/me      → return current user info from token
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from fastapi.security import HTTPAuthorizationCredentials

from server.core.database import get_db
from server.core.config import settings
from server.core.security import create_token, verify_token, bearer as _bearer
from server.models.users import User, UserSession

router = APIRouter(prefix="/auth", tags=["Auth"])
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── Schemas ──────────────────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    email: str
    password: str

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    full_name: str
    email: str
    user_id: str


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/login", response_model=LoginResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    """
    Đăng nhập bằng email + password.
    - Hash password với bcrypt rồi so sánh với password_hash trong DB.
    - Trả về JWT token + role để frontend lưu vào localStorage.
    """
    email = data.email.strip().lower()
    
    # ── Lookup user ──────────────────────────────────────────────────────────
    user: Optional[User] = (
        db.query(User)
        .filter(
            (User.email == email) | (User.student_id == email)
        )
        .first()
    )

    # Tài khoản không tồn tại hoặc mật khẩu sai → cùng thông báo lỗi
    # (tránh user enumeration attack)
    if not user or not pwd_ctx.verify(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị khóa. Vui lòng liên hệ quản trị viên.",
        )

    # ── Update last_login_at ──────────────────────────────────────────────────
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()

    # ── Issue JWT ─────────────────────────────────────────────────────────────
    token = create_token({
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
    })

    return LoginResponse(
        access_token=token,
        role=user.role,
        full_name=user.full_name,
        email=user.email,
        user_id=str(user.id),
    )


@router.get("/me")
def get_me(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    db: Session = Depends(get_db),
):
    """Lấy thông tin user hiện tại từ JWT token trong Authorization header."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Yêu cầu xác thực. Vui lòng đăng nhập.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = verify_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Token không hợp lệ")

    import uuid
    user = db.query(User).filter(User.id == uuid.UUID(user_id)).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị khóa.",
        )

    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "student_id": user.student_id,
        "major_code": user.major_code,
        "faculty": user.faculty,
        "avatar_url": user.avatar_url,
        "is_active": user.is_active,
        "year": user.year,
        "phone": user.phone,
    }


@router.post("/logout")
def logout():
    """Client chỉ cần xóa token khỏi localStorage."""
    return {"message": "Đã đăng xuất thành công"}
