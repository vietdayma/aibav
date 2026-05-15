import json
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from typing import Optional
from server.agents.bav_it_study_agent import stream_it_study_agent
from server.services.data_pipeline import quick_ingest
from server.core.minio_client import minio_client
from server.core.logging_config import setup_logger
from server.core.config import settings

logger = setup_logger("api.it_study")

router = APIRouter(prefix="/agents/it-study", tags=["Agent: IT Study Assistant 🎓"])


@router.post("/admin/ingest", summary="[Admin] Upload tài liệu CNTT vào ChromaDB")
async def ingest_it_study_documents(
    file: UploadFile = File(..., description="File PDF/DOCX/TXT — giáo trình, đề thi, bài giảng"),
    subject: str = Form("general", description="Tên môn học (vd: CSDL, HTTT, LT_OOP)"),
    doc_type: str = Form("it_study", description="Loại: it_study / lecture / exercise / exam"),
    chunk_size: int = Form(700),
):
    """
    Upload tài liệu CNTT vào ChromaDB `BAV_IT_Knowledge_Base`.
    Gọi endpoint này nhiều lần để upload nhiều file.
    Hỗ trợ: PDF, DOCX, DOC, TXT.
    """
    try:
        raw_bytes = await file.read()
        filename  = file.filename or "document"
        content_type = file.content_type or "application/octet-stream"

        logger.info(f"[IT Ingest] Đang xử lý: {filename} ({len(raw_bytes)} bytes)")

        # 1️⃣ Upload lên MinIO (lưu trữ file gốc)
        minio_object = f"{subject}/{filename}"
        minio_url = minio_client.upload_bytes(
            bucket_name="it-materials",
            object_name=minio_object,
            data=raw_bytes,
            content_type=content_type,
        )
        logger.info(f"[IT Ingest] MinIO: {minio_url or 'FAILED'}")

        # 2️⃣ Embed vào ChromaDB (vector search)
        outcome = quick_ingest(
            collection_name=settings.COLLECTION_IT_KNOWLEDGE,
            source=f"it_study/{subject}/{filename}",
            doc_type=doc_type,
            raw_bytes=raw_bytes,
            filename=filename,
            extra_metadata={
                "subject":   subject,
                "doc_type":  doc_type,
                "filename":  filename,
                "agent":     "it_study",
                "minio_url": minio_url or "",
            },
            chunk_size=chunk_size,
            chunk_overlap=80,
        )

        if outcome.get("status") == "committed":
            logger.info(f"[IT Ingest] ✅ {filename} → {outcome.get('chunks_committed')} chunks")
            return {
                "status":          "✅ success",
                "file":            filename,
                "chunks_committed": outcome.get("chunks_committed", 0),
                "collection":      settings.COLLECTION_IT_KNOWLEDGE,
                "minio_url":       minio_url,
                "minio_bucket":    "it-materials",
                "note": f"File đã lưu trữ tại MinIO và được index vào ChromaDB.",
            }
        else:
            raise HTTPException(422, f"Pipeline lỗi: {outcome.get('message', 'unknown')}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[IT Ingest] Lỗi: {e}")
        raise HTTPException(500, str(e))

@router.post("/chat/stream")
async def it_study_chat_stream(
    query: str = Form(..., description="Câu hỏi về kiến thức CNTT / bài tập"),
    chat_history: Optional[str] = Form(None),
):
    """
    SSE Streaming cho IT Study Agent.
    """
    logger.info(f"[API] POST /agents/it-study/chat/stream - Query: {query[:50]}")

    async def event_generator():
        try:
            parsed_history = []
            if chat_history:
                try:
                    parsed_history = json.loads(chat_history)
                except Exception:
                    pass

            async for event in stream_it_study_agent(query=query, chat_history=parsed_history):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"[API] IT Study agent error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )
