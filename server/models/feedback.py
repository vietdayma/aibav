import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Text, Float
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from server.core.database import Base


class MessageFeedback(Base):
    """User feedback on agent responses. Also stores optional RAGAS metrics."""
    __tablename__ = "message_feedback"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    message_id = Column(UUID(as_uuid=True), ForeignKey("messages.id", ondelete="CASCADE"))
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    rating = Column(Integer)                    # 1-5 stars
    feedback_type = Column(String(50))          # helpful, not_helpful, wrong, harmful
    comment = Column(Text)

    # Optional RAGAS auto-evaluation metrics (nullable)
    faithfulness = Column(Float)               # 0-1: does answer match context?
    answer_relevancy = Column(Float)           # 0-1: is answer relevant to question?
    context_precision = Column(Float)          # 0-1: are retrieved chunks precise?
    context_recall = Column(Float)             # 0-1: do chunks cover the answer?

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    message = relationship("Message", back_populates="feedback")
