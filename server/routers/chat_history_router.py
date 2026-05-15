from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel
from datetime import datetime

from server.core.database import get_db
from server.models.conversations import Conversation, Message as MessageModel
from server.models.agents import Agent
from server.core.logging_config import setup_logger

logger = setup_logger("api.chat_history")

router = APIRouter(prefix="/chats", tags=["Chat History 💬"])

# --- Schemas ---
class MessageBase(BaseModel):
    role: str
    content: str
    tool_calls: Optional[list] = None
    retrieved_context: Optional[list] = None
    # LLM metadata — để Agent Monitor tính được token và chi phí thật
    tokens_used: Optional[int] = None
    latency_ms: Optional[int] = None
    model_used: Optional[str] = None

class MessageCreate(MessageBase):
    conversation_id: UUID

class MessageResponse(MessageBase):
    id: UUID
    created_at: datetime
    class Config:
        from_attributes = True

class ConversationBase(BaseModel):
    title: str
    agent_code: str
    extra_data: Optional[dict] = None

class ConversationCreate(ConversationBase):
    id: Optional[UUID] = None
    user_id: Optional[UUID] = None

class ConversationResponse(BaseModel):
    id: UUID
    title: str
    agent_code: str
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True

class ConversationDetail(ConversationResponse):
    messages: List[MessageResponse] = []

# --- Endpoints ---

@router.get("/", response_model=List[ConversationResponse])
def get_conversations(
    agent_code: Optional[str] = None,
    user_id: Optional[UUID] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Conversation)
    if agent_code:
        # Join with Agent table to filter by agent_code
        query = query.join(Agent).filter(Agent.agent_code == agent_code)
    if user_id:
        query = query.filter(Conversation.user_id == user_id)
    
    return query.order_by(Conversation.updated_at.desc()).all()

@router.get("/{conversation_id}", response_model=ConversationDetail)
def get_conversation_detail(conversation_id: UUID, db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv

@router.post("/", response_model=ConversationResponse)
def create_conversation(payload: ConversationCreate, db: Session = Depends(get_db)):
    # Find agent by code
    agent = db.query(Agent).filter(Agent.agent_code == payload.agent_code).first()
    if not agent:
        # If agent doesn't exist, create it or handle error
        # For now, let's assume agents exist in the seeds, or create a dummy one
        logger.warning(f"Agent with code {payload.agent_code} not found. Creating placeholder.")
        
        nice_names = {
            "nghiencuu": "Nghiên cứu khoa học",
            "quydinh": "Quy chế & Quy định",
            "sukien": "Sự kiện & Hội thảo",
            "hocbong": "Học bổng sinh viên",
            "tuyendung": "Hỗ trợ Tuyển dụng",
            "it_study": "Hỗ trợ học tập CNTT"
        }
        display_name = nice_names.get(payload.agent_code, payload.agent_code)
        
        agent = Agent(agent_code=payload.agent_code, name=display_name, system_prompt="Placeholder")
        db.add(agent)
        db.commit()
        db.refresh(agent)

    new_conv = Conversation(
        id=payload.id,
        user_id=payload.user_id,
        agent_id=agent.id,
        title=payload.title,
        extra_data=payload.extra_data
    )
    db.add(new_conv)
    db.commit()
    db.refresh(new_conv)
    return new_conv

@router.patch("/{conversation_id}", response_model=ConversationResponse)
def update_conversation(conversation_id: UUID, title: str, db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    conv.title = title
    db.commit()
    db.refresh(conv)
    return conv

@router.post("/messages", response_model=MessageResponse)
def add_message(payload: MessageCreate, db: Session = Depends(get_db)):
    # Lấy agent_id tự động từ Conversation parent (không cần frontend truyền thêm)
    agent_id = None
    conv = db.query(Conversation).filter(Conversation.id == payload.conversation_id).first()
    if conv:
        agent_id = conv.agent_id

    new_msg = MessageModel(
        conversation_id=payload.conversation_id,
        role=payload.role,
        content=payload.content,
        tool_calls=payload.tool_calls,
        retrieved_context=payload.retrieved_context,
        agent_id=agent_id,                     # ← gắn agent_id thất
        tokens_used=payload.tokens_used,       # ← số token thực
        latency_ms=payload.latency_ms,         # ← độ trễ thực
        model_used=payload.model_used or "gpt-4o-mini",
    )
    db.add(new_msg)

    # Cập nhật conversation
    if conv:
        conv.last_message_at = datetime.now()

    db.commit()
    db.refresh(new_msg)
    return new_msg
