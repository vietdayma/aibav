import uuid
import json
from fastapi import APIRouter, Form
from fastapi.responses import StreamingResponse
from typing import Optional
from server.agents.bav_scholarship_agent import stream_scholarship_agent
from server.core.logging_config import setup_logger

logger = setup_logger("api.scholarship")

router = APIRouter(prefix="/agents/scholarship", tags=["Agent: Scholarship Assistant 🎓"])

@router.post("/chat/stream")
async def scholarship_chat_stream(
    query: str = Form(..., description="Câu hỏi về học bổng nội bộ / du học"),
    chat_history: Optional[str] = Form(None),
):
    """
    SSE Streaming cho Scholarship Agent.
    """
    logger.info(f"[API] POST /agents/scholarship/chat/stream - Query: {query[:50]}")

    async def event_generator():
        try:
            parsed_history = []
            if chat_history:
                try:
                    parsed_history = json.loads(chat_history)
                except Exception:
                    pass

            async for event in stream_scholarship_agent(query=query, chat_history=parsed_history):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"[API] Scholarship agent error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )

# ── SCHOLARSHIP APPLICATION ENDPOINT ───────────────────────────────────────
from pydantic import BaseModel
from sqlalchemy.orm import Session
from fastapi import Depends, HTTPException
from server.core.database import get_db
from server.models.scholarship import ScholarshipApplication

class ScholarshipApplicationRequest(BaseModel):
    scholarship_id: str
    scholarship_title: str
    full_name: str
    student_id: str
    email: str
    phone: str
    gpa: float
    reason: str

@router.post("/apply")
async def apply_scholarship(data: ScholarshipApplicationRequest, db: Session = Depends(get_db)):
    """
    Nhận form ứng tuyển học bổng từ Frontend widget.
    Lưu thông tin ứng tuyển vào database.
    """
    logger.info(f"[API] Scholarship application: scholarship_id={data.scholarship_id}, msv={data.student_id}")

    try:
        safe_id = data.scholarship_id if len(data.scholarship_id) == 36 else str(uuid.uuid4())
        new_app = ScholarshipApplication(
            scholarship_id=safe_id,
            scholarship_title=data.scholarship_title,
            full_name=data.full_name,
            student_id=data.student_id,
            email=data.email,
            phone=data.phone,
            gpa=data.gpa,
            reason=data.reason
        )
        db.add(new_app)
        db.commit()
        db.refresh(new_app)

        return {
            "status": "success",
            "message": f"Ứng tuyển học bổng '{data.scholarship_title}' thành công!",
            "application_id": str(new_app.id)
        }
    except Exception as e:
        db.rollback()
        logger.error(f"[API] Error saving scholarship application: {e}")
        raise HTTPException(status_code=500, detail="Lỗi khi lưu thông tin ứng tuyển.")

@router.get("/admin/applications")
async def get_all_applications(db: Session = Depends(get_db)):
    """
    [Admin] Lấy danh sách toàn bộ hồ sơ ứng tuyển học bổng.
    """
    apps = db.query(ScholarshipApplication).order_by(ScholarshipApplication.created_at.desc()).all()
    return apps
