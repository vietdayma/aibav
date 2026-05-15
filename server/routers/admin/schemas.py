"""
Admin Pydantic Schemas — Shared across all admin sub-routers.
Includes strict input validation to prevent injection and mass-assignment attacks.
"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel, EmailStr, field_validator, model_validator
import re


# ── Allowed role values ───────────────────────────────────────────────────────
ALLOWED_ROLES    = {"student", "admin", "staff"}
ALLOWED_CATEGORIES = {"internal", "external"}
ALLOWED_STATUS_SCHOLARSHIP = {"open", "closed", "draft"}
ALLOWED_STATUS_EVENT = {"upcoming", "ongoing", "ended"}


def _strip(v: Optional[str]) -> Optional[str]:
    return v.strip() if v else v


def _no_html(v: Optional[str], field_name: str = "Trường") -> Optional[str]:
    """Reject any value containing HTML/script tags."""
    if v and re.search(r"<[^>]+>", v):
        raise ValueError(f"{field_name} không được chứa HTML.")
    return v


# ── User Schemas ──────────────────────────────────────────────────────────────

class UserCreateSchema(BaseModel):
    email: EmailStr                         # validates email format
    full_name: str
    password: str
    role: str = "student"
    student_id: Optional[str] = None
    phone: Optional[str] = None
    major_code: Optional[str] = None
    year: Optional[int] = None
    faculty: Optional[str] = None

    @field_validator("full_name", mode="before")
    @classmethod
    def validate_full_name(cls, v):
        v = _strip(v)
        _no_html(v, "Họ tên")
        if not v or len(v) < 2:
            raise ValueError("Họ tên phải có ít nhất 2 ký tự.")
        if len(v) > 200:
            raise ValueError("Họ tên không được quá 200 ký tự.")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError("Mật khẩu phải có ít nhất 8 ký tự.")
        if len(v) > 128:
            raise ValueError("Mật khẩu không được quá 128 ký tự.")
        return v

    @field_validator("role")
    @classmethod
    def validate_role(cls, v):
        if v not in ALLOWED_ROLES:
            raise ValueError(f"Role không hợp lệ. Chỉ chấp nhận: {ALLOWED_ROLES}")
        return v

    @field_validator("student_id", mode="before")
    @classmethod
    def validate_student_id(cls, v):
        if v is None:
            return v
        v = _strip(v)
        if v and not re.match(r"^[A-Za-z0-9_-]{3,20}$", v):
            raise ValueError("Mã sinh viên chỉ được chứa chữ cái, số, gạch dưới (3-20 ký tự).")
        return v

    @field_validator("phone", mode="before")
    @classmethod
    def validate_phone(cls, v):
        if v is None:
            return v
        v = _strip(v)
        if v and not re.match(r"^[0-9+\-\s]{7,15}$", v):
            raise ValueError("Số điện thoại không hợp lệ.")
        return v

    @field_validator("year")
    @classmethod
    def validate_year(cls, v):
        if v is not None and not (1 <= v <= 6):
            raise ValueError("Năm học phải từ 1 đến 6.")
        return v


class UserUpdateSchema(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    student_id: Optional[str] = None
    role: Optional[str] = None
    major_code: Optional[str] = None
    year: Optional[int] = None
    faculty: Optional[str] = None
    is_active: Optional[bool] = None

    @field_validator("full_name", mode="before")
    @classmethod
    def validate_full_name(cls, v):
        if v is None:
            return v
        v = _strip(v)
        _no_html(v, "Họ tên")
        if len(v) < 2 or len(v) > 200:
            raise ValueError("Họ tên phải từ 2-200 ký tự.")
        return v

    @field_validator("role")
    @classmethod
    def validate_role(cls, v):
        if v is not None and v not in ALLOWED_ROLES:
            raise ValueError(f"Role không hợp lệ. Chỉ chấp nhận: {ALLOWED_ROLES}")
        return v

    @field_validator("year")
    @classmethod
    def validate_year(cls, v):
        if v is not None and not (1 <= v <= 6):
            raise ValueError("Năm học phải từ 1 đến 6.")
        return v

    @field_validator("phone", mode="before")
    @classmethod
    def validate_phone(cls, v):
        if v is None:
            return v
        v = _strip(v)
        if v and not re.match(r"^[0-9+\-\s]{7,15}$", v):
            raise ValueError("Số điện thoại không hợp lệ.")
        return v


# ── Event Schemas ─────────────────────────────────────────────────────────────

class EventCreateSchema(BaseModel):
    title: str
    date: Optional[datetime] = None
    location: Optional[str] = None
    capacity: int = 100
    category: Optional[str] = None
    credit_points: int = 0
    description: Optional[str] = None
    banner_url: Optional[str] = None

    @field_validator("title", mode="before")
    @classmethod
    def validate_title(cls, v):
        v = _strip(v)
        _no_html(v, "Tên sự kiện")
        if not v or len(v) < 3:
            raise ValueError("Tên sự kiện phải có ít nhất 3 ký tự.")
        if len(v) > 500:
            raise ValueError("Tên sự kiện không được quá 500 ký tự.")
        return v

    @field_validator("capacity")
    @classmethod
    def validate_capacity(cls, v):
        if not (1 <= v <= 100_000):
            raise ValueError("Sức chứa phải từ 1 đến 100,000.")
        return v

    @field_validator("credit_points")
    @classmethod
    def validate_credit_points(cls, v):
        if not (0 <= v <= 50):
            raise ValueError("Điểm rèn luyện phải từ 0 đến 50.")
        return v

    @field_validator("banner_url", mode="before")
    @classmethod
    def validate_banner_url(cls, v):
        if v is None:
            return v
        v = _strip(v)
        if v and not v.startswith(("http://", "https://")):
            raise ValueError("banner_url phải là URL hợp lệ.")
        return v

    @field_validator("description", mode="before")
    @classmethod
    def validate_description(cls, v):
        if v is None:
            return v
        _no_html(v, "Mô tả")
        return _strip(v)


class EventUpdateSchema(BaseModel):
    title: Optional[str] = None
    date: Optional[datetime] = None
    location: Optional[str] = None
    capacity: Optional[int] = None
    category: Optional[str] = None
    credit_points: Optional[int] = None
    description: Optional[str] = None
    banner_url: Optional[str] = None
    status: Optional[str] = None
    is_active: Optional[bool] = None

    @field_validator("title", mode="before")
    @classmethod
    def validate_title(cls, v):
        if v is None:
            return v
        v = _strip(v)
        _no_html(v, "Tên sự kiện")
        if len(v) < 3 or len(v) > 500:
            raise ValueError("Tên sự kiện phải từ 3-500 ký tự.")
        return v

    @field_validator("capacity")
    @classmethod
    def validate_capacity(cls, v):
        if v is not None and not (1 <= v <= 100_000):
            raise ValueError("Sức chứa phải từ 1 đến 100,000.")
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v):
        if v is not None and v not in ALLOWED_STATUS_EVENT:
            raise ValueError(f"Status không hợp lệ. Chỉ chấp nhận: {ALLOWED_STATUS_EVENT}")
        return v


# ── Scholarship Schemas ───────────────────────────────────────────────────────

class ScholarshipCreateSchema(BaseModel):
    title: str
    provider: str
    amount: Optional[str] = None
    description: Optional[str] = None
    deadline: Optional[datetime] = None
    gpa_required: float = 0.0
    category: str = "internal"
    requirements: Optional[str] = None
    banner_url: Optional[str] = None

    @field_validator("title", mode="before")
    @classmethod
    def validate_title(cls, v):
        v = _strip(v)
        _no_html(v, "Tên học bổng")
        if not v or len(v) < 3:
            raise ValueError("Tên học bổng phải có ít nhất 3 ký tự.")
        if len(v) > 500:
            raise ValueError("Tên học bổng không được quá 500 ký tự.")
        return v

    @field_validator("provider", mode="before")
    @classmethod
    def validate_provider(cls, v):
        v = _strip(v)
        _no_html(v, "Nhà tài trợ")
        if not v or len(v) < 2:
            raise ValueError("Tên nhà tài trợ phải có ít nhất 2 ký tự.")
        return v

    @field_validator("gpa_required")
    @classmethod
    def validate_gpa(cls, v):
        if not (0.0 <= v <= 4.0):
            raise ValueError("GPA phải từ 0.0 đến 4.0.")
        return round(v, 2)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v):
        if v not in ALLOWED_CATEGORIES:
            raise ValueError(f"Category không hợp lệ. Chỉ chấp nhận: {ALLOWED_CATEGORIES}")
        return v

    @field_validator("banner_url", mode="before")
    @classmethod
    def validate_banner_url(cls, v):
        if v is None:
            return v
        v = _strip(v)
        if v and not v.startswith(("http://", "https://")):
            raise ValueError("banner_url phải là URL hợp lệ.")
        return v


class ScholarshipUpdateSchema(BaseModel):
    title: Optional[str] = None
    provider: Optional[str] = None
    amount: Optional[str] = None
    description: Optional[str] = None
    deadline: Optional[datetime] = None
    gpa_required: Optional[float] = None
    category: Optional[str] = None
    status: Optional[str] = None
    requirements: Optional[str] = None
    is_active: Optional[bool] = None

    @field_validator("gpa_required")
    @classmethod
    def validate_gpa(cls, v):
        if v is not None and not (0.0 <= v <= 4.0):
            raise ValueError("GPA phải từ 0.0 đến 4.0.")
        return round(v, 2) if v is not None else v

    @field_validator("category")
    @classmethod
    def validate_category(cls, v):
        if v is not None and v not in ALLOWED_CATEGORIES:
            raise ValueError(f"Category không hợp lệ. Chỉ chấp nhận: {ALLOWED_CATEGORIES}")
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v):
        if v is not None and v not in ALLOWED_STATUS_SCHOLARSHIP:
            raise ValueError(f"Status không hợp lệ. Chỉ chấp nhận: {ALLOWED_STATUS_SCHOLARSHIP}")
        return v

    @field_validator("title", mode="before")
    @classmethod
    def validate_title(cls, v):
        if v is None:
            return v
        v = _strip(v)
        _no_html(v, "Tên học bổng")
        if len(v) < 3 or len(v) > 500:
            raise ValueError("Tên học bổng phải từ 3-500 ký tự.")
        return v
