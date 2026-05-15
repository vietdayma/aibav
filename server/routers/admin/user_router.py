"""
Admin User CRUD Router
Endpoints: /admin/users/...
"""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
from passlib.context import CryptContext

from server.core.database import get_db
from server.models.users import User
from .schemas import UserCreateSchema, UserUpdateSchema

router = APIRouter(tags=["Admin — Users"])
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


def serialize_user(u: User) -> dict:
    return {
        "id": str(u.id),
        "student_id": u.student_id,
        "email": u.email,
        "full_name": u.full_name,
        "phone": u.phone,
        "role": u.role,
        "major_code": u.major_code,
        "year": u.year,
        "faculty": u.faculty,
        "avatar_url": u.avatar_url,
        "is_active": u.is_active,
        "email_verified": u.email_verified,
        "created_at": u.created_at.isoformat() if u.created_at else None,
        "updated_at": u.updated_at.isoformat() if u.updated_at else None,
        "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
    }


@router.get("/users")
def list_users(
    search: Optional[str] = Query(None, description="Search by name, email, student_id"),
    role: Optional[str] = Query(None, description="student | admin | staff | all"),
    is_active: Optional[bool] = Query(None),
    major_code: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Danh sách người dùng với pagination và filters."""
    q = db.query(User)

    if search:
        pattern = f"%{search}%"
        q = q.filter(
            or_(
                User.full_name.ilike(pattern),
                User.email.ilike(pattern),
                User.student_id.ilike(pattern),
            )
        )
    if role and role != "all":
        q = q.filter(User.role == role)
    if is_active is not None:
        q = q.filter(User.is_active == is_active)
    if major_code:
        q = q.filter(User.major_code == major_code)

    total = q.count()
    users = (
        q.order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "items": [serialize_user(u) for u in users],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


@router.post("/users", status_code=201)
def create_user(data: UserCreateSchema, db: Session = Depends(get_db)):
    """Tạo tài khoản người dùng mới."""
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="Email đã tồn tại trong hệ thống")
    if data.student_id and db.query(User).filter(User.student_id == data.student_id).first():
        raise HTTPException(status_code=400, detail="Mã sinh viên đã tồn tại")

    new_user = User(
        email=data.email,
        full_name=data.full_name,
        password_hash=pwd_ctx.hash(data.password),
        role=data.role,
        student_id=data.student_id,
        phone=data.phone,
        major_code=data.major_code,
        year=data.year,
        faculty=data.faculty,
        is_active=True,
    )
    db.add(new_user)
    try:
        db.commit()
        db.refresh(new_user)
        return serialize_user(new_user)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/users/{user_id}")
def get_user(user_id: str, db: Session = Depends(get_db)):
    """Chi tiết một người dùng."""
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    user = db.query(User).filter(User.id == uid).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    return serialize_user(user)


@router.patch("/users/{user_id}")
def update_user(user_id: str, data: UserUpdateSchema, db: Session = Depends(get_db)):
    """Cập nhật thông tin người dùng."""
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    user = db.query(User).filter(User.id == uid).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")

    update_data = data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(user, key, value)

    try:
        db.commit()
        db.refresh(user)
        return serialize_user(user)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/users/{user_id}")
def delete_user(user_id: str, hard: bool = Query(False), db: Session = Depends(get_db)):
    """Xóa người dùng. hard=False → soft delete, hard=True → xóa vĩnh viễn."""
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    user = db.query(User).filter(User.id == uid).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")

    if hard:
        db.delete(user)
    else:
        user.is_active = False

    db.commit()
    return {"message": f"Đã {'xóa vĩnh viễn' if hard else 'khóa'} tài khoản {user.full_name}"}


@router.post("/users/{user_id}/toggle-status")
def toggle_user_status(user_id: str, db: Session = Depends(get_db)):
    """Bật/tắt trạng thái hoạt động của người dùng nhanh."""
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    user = db.query(User).filter(User.id == uid).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    user.is_active = not user.is_active
    db.commit()
    return {"id": str(user.id), "is_active": user.is_active}
