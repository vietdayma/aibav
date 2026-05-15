import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text, ForeignKey, Integer, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from server.core.database import Base

class Event(Base):
    __tablename__ = "events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id = Column(String, unique=True, index=True) # ID định danh (vd: evt_wfis_2026)
    name = Column(String, nullable=False)
    description = Column(Text)
    start_date = Column(DateTime)
    end_date = Column(DateTime)
    location = Column(String)
    image_url = Column(String) # Link ảnh từ MinIO
    point_reward = Column(Integer, default=0) # Điểm rèn luyện
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class EventRegistration(Base):
    __tablename__ = "event_registrations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id = Column(String, index=True) # Có thể liên kết với Event.event_id
    event_name = Column(String)
    ho_va_ten = Column(String, nullable=False)
    ma_sinh_vien = Column(String, nullable=False, index=True)
    so_dien_thoai = Column(String)
    email = Column(String)
    lop_khoa_hoc = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
