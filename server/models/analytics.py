import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Text, Float, Boolean, DECIMAL
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from server.core.database import Base


class UsageEvent(Base):
    """Track API usage per user/agent for analytics dashboard."""
    __tablename__ = "usage_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"))
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"))

    event_type = Column(String(100))             # start_chat, send_message, feedback
    tokens_used = Column(Integer)
    latency_ms = Column(Integer)
    cost_usd = Column(DECIMAL(10, 6))
    device_type = Column(String(50))

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    conversation = relationship("Conversation", back_populates="usage_events")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"))
    notification_type = Column(String(50), nullable=False)   # system, agent_reply, scholarship_alert
    title = Column(String(255))
    content = Column(Text)
    action_url = Column(Text)
    is_read = Column(Boolean, default=False)
    priority = Column(String(20), default="normal")          # low, normal, high, urgent
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    read_at = Column(DateTime(timezone=True))

    user = relationship("User", back_populates="notifications")
