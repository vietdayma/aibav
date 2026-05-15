"""
Job Agent Router — API endpoints cho Job Agent + Admin Visibility
"""
import json
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
from sqlalchemy.orm import Session

from server.services.cv_parser import parse_cv_from_file
from server.core.logging_config import setup_logger
from server.core.database import get_db
from server.models.jobs import Job
from server.agents.bav_job_agent import stream_evaluate_cv_vs_jd

logger = setup_logger("api.bav_job_agent")

router = APIRouter(prefix="/agents/job", tags=["Agent: Job Matching 💼"])


# ──────────────────────────────────────────────────────
# MAIN: True SSE Streaming Endpoint
# ──────────────────────────────────────────────────────
@router.post("/evaluate/stream")
async def evaluate_stream(
    query: str = Form(..., description="Vị trí muốn ứng tuyển / câu hỏi"),
    cv_file: Optional[UploadFile] = File(None),
    chat_history: Optional[str] = Form(None),
):
    """
    True SSE Streaming cho Job Agent.
    Luồng: Tavily search → n8n scrape+clean+index → BM25 retrieve → LLM evaluate+stream.
    """
    logger.info(f"[API] POST /agents/job/evaluate/stream - Query: {query[:50]}")

    async def event_generator():
        try:
            cv_text = ""
            if cv_file:
                cv_text = await parse_cv_from_file(cv_file)

            parsed_history = []
            if chat_history:
                try:
                    parsed_history = json.loads(chat_history)
                except Exception:
                    pass

            async for event in stream_evaluate_cv_vs_jd(
                query=query,
                cv_text=cv_text,
                chat_history=parsed_history
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"[API] stream job error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )


# ──────────────────────────────────────────────────────
# N8N INGEST: Nhận JD đã clean từ n8n Code Node → index vào Postgres + ChromaDB
# ──────────────────────────────────────────────────────
class N8NIngestPayload(BaseModel):
    """
    Payload từ n8n Python Code Node gửi về (đã clean + extract sẵn).

    n8n HTTP Request node (sau Code Node) cấu hình:
    - Method: POST  
    - URL: {NGROK_URL}/api/v1/agents/job/ingest
    - Body (JSON):
        {
          "url":      "{{ $('Trigger: Nhận Request').item.json.body.url }}",
          "jd_text":  "{{ $json.jd_text }}",
          "company":  "{{ $('Trigger: Nhận Request').item.json.body.company }}",
          "title":    "{{ $json.title }}",
          "salary":   "{{ $json.salary }}",
          "hr_email": "{{ $json.hr_email }}",
          "hr_phone": "{{ $json.hr_phone }}",
          "deadline": "{{ $json.deadline }}"
        }
    """
    url: str
    jd_text: str          # Clean text từ n8n Python Code Node
    company: str = ""
    title: str = ""
    salary: str = ""
    hr_email: str = ""
    hr_phone: str = ""
    deadline: str = ""

@router.post("/ingest", summary="[n8n → FastAPI] Nhận JD đã clean từ n8n, index vào DB + ChromaDB")
async def ingest_from_n8n(payload: N8NIngestPayload, db: Session = Depends(get_db)):
    """
    Nhận JD đã được clean bởi n8n Python Code Node.
    KHÔNG clean lại, index thẳng vào ChromaDB + PostgreSQL.
    """
    logger.info(f"[n8n Ingest] {payload.url[:60]} | {len(payload.jd_text)} chars | title='{payload.title[:40]}'")

    if not payload.jd_text or len(payload.jd_text) < 50:
        raise HTTPException(status_code=400, detail="jd_text quá ngắn hoặc rỗng")

    try:
        from server.services.job_indexer import index_jd_to_store

        # Đóng gói các field đã extract từ n8n → không cần clean lại
        clean_data = {
            "jd_summary": payload.jd_text,
            "title":      payload.title,
            "salary":     payload.salary,
            "hr_email":   payload.hr_email,
            "hr_phone":   payload.hr_phone,
            "deadline":   payload.deadline,
            "company":    payload.company,
        }

        # Index vào ChromaDB + PostgreSQL
        doc_id = index_jd_to_store(payload.url, clean_data, company=payload.company)

        logger.info(f"[n8n Ingest] Index OK: doc_id={doc_id}")
        
        return {
            "status": "ok",
            "doc_id": doc_id,
            "url": payload.url,
            "title": clean_data.get("title"),
            "company": payload.company,
            "hr_email": clean_data.get("hr_email"),
            "hr_phone": clean_data.get("hr_phone"),
            "salary": clean_data.get("salary"),
            "jd_summary_length": len(clean_data.get("jd_summary", "")),
            "raw_length": len(payload.jd_text),
        }
    except Exception as e:
        logger.error(f"[n8n Ingest] Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ──────────────────────────────────────────────────────
# N8N INGEST ZONE 2: Nhận dữ liệu text từ crawl nội bộ (HVNH)
# ──────────────────────────────────────────────────────
class N8NCrawlPayload(BaseModel):
    """
    Payload từ n8n nhánh crawl_hvnh.
    n8n gửi lên nội dung thô (text/markdown) sau khi HTTP Request node lấy nội dung.
    """
    url: str
    content: Optional[str] = ""
    title: Optional[str] = "Tài liệu nội bộ HVNH"

@router.post("/crawl-hvnh", summary="[n8n → FastAPI] Nhận data từ nhánh crawl_hvnh nội bộ")
async def ingest_crawl_hvnh(payload: N8NCrawlPayload, db: Session = Depends(get_db)):
    """
    Nhận dữ liệu từ webhook nhánh 2 của n8n (HTTP Request 1).
    Index vào ChromaDB collection hvnh_knowledge_base (của Regulation Agent).
    """
    logger.info(f"[n8n Zone 2] Nhận crawl_hvnh: {payload.url[:60]}")
    
    # Optional shortcut: Forward to Regulation Router's ingest logic
    # Hoặc tự xử lý chia chunk và nhúng tại đây
    if not payload.content or len(payload.content) < 20:
        return {"status": "ignored", "reason": "Content quá ngắn hoặc rỗng"}
        
    try:
        from server.routers.bav_regulation_router import IngestRequest, ingest_document
        
        req = IngestRequest(
            content=payload.content,
            source=payload.url,
            title=payload.title,
            doc_type="crawler_sync"
        )
        # Gọi thẳng logic ingest của Regulation Agent
        result = await ingest_document(req)
        
        logger.info(f"[n8n Zone 2] Đã forward sang Regulation ingest OK")
        return {"status": "ok", "forwarded_to_regulation": True, "details": result}
        
    except Exception as e:
        logger.error(f"[n8n Zone 2] Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ──────────────────────────────────────────────────────
# ADMIN: List all indexed JDs
# ──────────────────────────────────────────────────────
@router.get("/indexed-jds", summary="[Admin] Danh sách JD đã index")
def list_indexed_jds(
    skip: int = 0,
    limit: int = 20,
    active_only: bool = True,
    db: Session = Depends(get_db),
):
    """
    Xem toàn bộ JD đã được scrape + clean + index.
    Hiển thị metadata: title, company, hr_email, salary, expires_at, url.
    Dùng để kiểm tra dữ liệu raw từ n8n pipeline.
    """
    query = db.query(Job)
    if active_only:
        query = query.filter(Job.is_active == True)
    jobs = query.order_by(Job.created_at.desc()).offset(skip).limit(limit).all()

    return {
        "total": query.count(),
        "skip": skip,
        "limit": limit,
        "jobs": [
            {
                "id": str(j.id),
                "title": j.job_title,
                "company": j.company,
                "url": j.url,
                "salary": j.salary,
                "hr_email": j.hr_email,
                "hr_phone": j.hr_phone,
                "is_active": j.is_active,
                "expires_at": j.expires_at.isoformat() if j.expires_at else None,
                "created_at": j.created_at.isoformat() if j.created_at else None,
            }
            for j in jobs
        ],
    }


# ──────────────────────────────────────────────────────
# ADMIN: View clean JD + raw markdown
# ──────────────────────────────────────────────────────
@router.get("/indexed-jds/{job_id}", summary="[Admin] Xem chi tiết 1 JD (clean + raw)")
def get_indexed_jd(job_id: str, db: Session = Depends(get_db)):
    """
    Xem nội dung chi tiết của 1 JD: clean summary và raw markdown từ n8n.
    """
    from uuid import UUID
    try:
        uid = UUID(job_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="job_id không hợp lệ (cần UUID)")

    job = db.query(Job).filter(Job.id == uid).first()
    if not job:
        raise HTTPException(status_code=404, detail="Không tìm thấy JD")

    return {
        "id": str(job.id),
        "url": job.url,
        "title": job.job_title,
        "company": job.company,
        "salary": job.salary,
        "hr_email": job.hr_email,
        "hr_phone": job.hr_phone,
        "expires_at": job.expires_at.isoformat() if job.expires_at else None,
        "is_active": job.is_active,
        "jd_summary": job.jd_summary,           # Clean text ≤ 2000 chars (input LLM)
        "raw_markdown_preview": (job.raw_markdown or "")[:3000],  # Raw từ n8n (preview 3k)
        "raw_markdown_length": len(job.raw_markdown or ""),
    }


# ──────────────────────────────────────────────────────
# ADMIN: Trigger re-index thủ công 1 URL
# ──────────────────────────────────────────────────────
@router.post("/indexed-jds/reindex", summary="[Admin] Re-index 1 JD URL")
async def reindex_jd(url: str, company: str = "", db: Session = Depends(get_db)):
    """
    Trigger cào + clean + index lại 1 URL cụ thể.
    Hữu ích khi muốn cập nhật JD đã cũ.
    """
    from server.services.job_indexer import scrape_and_index_url
    result = await scrape_and_index_url(url, company=company)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "Lỗi không xác định"))
    return result


# ──────────────────────────────────────────────────────
# ADMIN: Purge expired JDs
# ──────────────────────────────────────────────────────
@router.delete("/indexed-jds/expired", summary="[Admin] Xóa JD hết hạn")
def purge_expired(db: Session = Depends(get_db)):
    """
    Xóa tất cả JD đã quá expires_at khỏi PostgreSQL và ChromaDB.
    """
    from server.services.job_indexer import purge_expired_jobs
    result = purge_expired_jobs()
    return {
        "status": "ok",
        "deleted_postgresql": result.get("deleted_pg", 0),
        "deleted_chromadb": result.get("deleted_chroma", 0),
    }
