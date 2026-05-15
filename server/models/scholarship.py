import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text, Integer, Float, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from server.core.database import Base


class Scholarship(Base):
    """Chương trình học bổng nội bộ HVNH và ngoài trường."""
    __tablename__ = "scholarships"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(500), nullable=False)
    provider = Column(String(255), nullable=False)        # HVNH, KOICA, EU Commission...
    amount = Column(String(255))                          # "3,000,000đ/kỳ", "Full Scholarship"
    description = Column(Text)
    deadline = Column(DateTime(timezone=True))
    gpa_required = Column(Float, default=0.0)
    category = Column(String(50), default="internal")    # internal | external
    status = Column(String(50), default="open")          # open | closed | draft
    applicant_count = Column(Integer, default=0)         # counter cache
    banner_url = Column(String(1000))                    # MinIO image link
    requirements = Column(Text)                          # Yêu cầu hồ sơ
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class ScholarshipApplication(Base):
    __tablename__ = "scholarship_applications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scholarship_id = Column(UUID(as_uuid=True), ForeignKey("scholarships.id"), index=True)
    scholarship_title = Column(String)
    full_name = Column(String, nullable=False)
    student_id = Column(String, nullable=False, index=True)
    email = Column(String)
    phone = Column(String)
    gpa = Column(Float)
    reason = Column(Text) # Lý do ứng tuyển
    status = Column(String, default="pending") # pending | approved | rejected
    created_at = Column(DateTime(timezone=True), server_default=func.now())
