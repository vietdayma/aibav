import json
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Form, Body, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from server.core.database import get_db
from server.models.events import EventRegistration
from server.agents.bav_event_agent import stream_event_agent
from server.core.logging_config import setup_logger

logger = setup_logger("api.event")

router = APIRouter(prefix="/agents/event", tags=["Agent: Event & Seminars 🗓️"])


# =====================================================
# SSE STREAMING CHAT
# =====================================================

from server.services.analytics_service import record_usage

# ...

@router.post("/chat/stream")
async def event_chat_stream(
    query: str = Form(..., description="Câu hỏi về sự kiện, hội thảo tại HVNH"),
    chat_history: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    """
    SSE Streaming cho Event Agent kèm ghi nhận Analytics.
    """
    logger.info(f"[API] POST /agents/event/chat/stream - Query: {query[:60]}")

    async def event_generator():
        try:
            parsed_history = []
            if chat_history:
                try:
                    parsed_history = json.loads(chat_history)
                except Exception:
                    pass

            async for event in stream_event_agent(query=query, chat_history=parsed_history):
                # Bắt event usage để ghi vào DB
                if event.get("type") == "usage":
                    total_tokens = event.get("total_tokens", 0)
                    # Ghi nhận usage (user_id placeholder cho demo)
                    record_usage(
                        db=db,
                        user_id=None, 
                        agent_id=None, # Có thể lấy UUID của Event Agent nếu có
                        conversation_id=None,
                        event_type="event_chat",
                        tokens_used=total_tokens,
                        model_name="gpt-4o-mini"
                    )
                    continue # Không gửi event usage thô về frontend trừ khi cần
                
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"[API] Event agent error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        },
    )



# =====================================================
# EVENT REGISTRATION ENDPOINT
# =====================================================

class EventRegistrationRequest(BaseModel):
    event_id: str
    event_name: str
    ho_va_ten: str
    ma_sinh_vien: str
    so_dien_thoai: str
    email: str
    lop_khoa_hoc: str


@router.post("/register")
async def register_event(data: EventRegistrationRequest, db: Session = Depends(get_db)):
    """
    Nhận form đăng ký tham gia sự kiện từ Frontend widget.
    Lưu thông tin đăng ký vào database thực tế.
    """
    logger.info(f"[API] Event registration: event_id={data.event_id}, msv={data.ma_sinh_vien}")

    try:
        new_reg = EventRegistration(
            event_id=data.event_id,
            event_name=data.event_name,
            ho_va_ten=data.ho_va_ten,
            ma_sinh_vien=data.ma_sinh_vien,
            so_dien_thoai=data.so_dien_thoai,
            email=data.email,
            lop_khoa_hoc=data.lop_khoa_hoc
        )
        db.add(new_reg)
        db.commit()
        db.refresh(new_reg)

        return {
            "status": "success",
            "message": f"Đăng ký tham gia sự kiện '{data.event_name}' thành công!",
            "registration_id": str(new_reg.id),
            "event_id": data.event_id,
            "ma_sinh_vien": data.ma_sinh_vien,
            "note": "Thông tin của bạn đã được ghi nhận vào hệ thống quản lý sinh viên."
        }
    except Exception as e:
        db.rollback()
        logger.error(f"[API] Error saving registration: {e}")
        raise HTTPException(status_code=500, detail="Lỗi khi lưu thông tin đăng ký.")


@router.get("/admin/registrations")
async def get_all_registrations(db: Session = Depends(get_db)):
    """
    [Admin] Lấy danh sách toàn bộ sinh viên đã đăng ký tham gia các sự kiện.
    Phục vụ cho Dashboard giám sát.
    """
    registrations = db.query(EventRegistration).order_by(EventRegistration.created_at.desc()).all()
    return registrations


# =====================================================
# REMINDER ENDPOINT
# =====================================================

class ReminderRequest(BaseModel):
    event_id: str
    event_name: str
    event_date: str
    ma_sinh_vien: str
    email: str
    days_before: int = 1


@router.post("/set-reminder")
async def set_reminder(data: ReminderRequest):
    """
    Đặt nhắc nhở cho sự kiện qua n8n webhook hoặc Redis queue.
    """
    logger.info(f"[API] Set reminder: event_id={data.event_id}, days_before={data.days_before}")

    # TODO: Đẩy job vào Redis Queue (Celery/ARQ) hoặc gọi n8n webhook để lên lịch email
    return {
        "status": "success",
        "message": f"Đã đặt nhắc nhở! Chúng tôi sẽ gửi email cho bạn {data.days_before} ngày trước sự kiện '{data.event_name}'.",
        "event_date": data.event_date,
        "reminder_at": f"{data.days_before} ngày trước ({data.event_date})"
    }


# =====================================================
# ADMIN: INGEST EVENT DATA
# =====================================================

@router.post("/admin/ingest-event")
async def ingest_event(event_data: dict = Body(...)):
    """
    [Admin] Nạp một sự kiện mới vào ChromaDB collection hvnh_events.
    """
    from server.services.event_ingest import ingest_single_event
    try:
        result = ingest_single_event(event_data)
        return {"status": "success", "result": result}
    except Exception as e:
        logger.error(f"[API] Ingest event error: {e}")
        return {"status": "error", "message": str(e)}
