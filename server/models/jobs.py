import uuid
from datetime import datetime, timedelta
from sqlalchemy import Column, String, DateTime, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from server.core.database import Base


class Job(Base):
    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    url = Column(String(1000), unique=True, nullable=False, index=True)

    # Cleaned / structured fields
    job_title = Column(String(500), nullable=True)
    company = Column(String(500), nullable=True)
    salary = Column(String(200), nullable=True)
    hr_email = Column(String(300), nullable=True)
    hr_phone = Column(String(100), nullable=True)
    deadline = Column(String(100), nullable=True)  # deadline thật parse từ JD (vd: "30/03/2025")
    jd_summary = Column(Text, nullable=True)   # Cleaned text ≤ 2000 chars

    # Raw data (for admin visibility)
    raw_markdown = Column(Text, nullable=True)

    # Lifecycle
    is_active = Column(Boolean, default=True, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
