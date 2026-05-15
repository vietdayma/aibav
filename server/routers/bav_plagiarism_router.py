import json
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from typing import Optional
from server.agents.bav_plagiarism_agent import stream_plagiarism_check_agent
from server.services.file_parser import extract_text_from_bytes
from server.services.data_pipeline import quick_ingest
from server.core.minio_client import minio_client
from server.core.logging_config import setup_logger
from server.core.config import settings

logger = setup_logger("api.plagiarism")

router = APIRouter(prefix="/agents/plagiarism", tags=["Agent: Plagiarism Checker ⚖️"])


@router.post("/admin/ingest", summary="[Admin] Upload tài liệu nguồn vào DB đối soát đạo văn")
async def ingest_academic_sources(
    file: UploadFile = File(..., description="Đồ án, bài báo, luận văn (PDF/DOCX) để làm nguồn đối soát"),
    source_type: str = Form("do_an", description="Loại nguồn: do_an / bai_bao / luan_van / tap_chi"),
    author: str = Form("", description="Tên tác giả (nếu biết)"),
    year: str = Form("", description="Năm công bố"),
    chunk_size: int = Form(500, description="Chunk nhỏ hơn để matching chính xác hơn"),
):
    """
    Upload tài liệu học thuật vào ChromaDB `BAV_Academic_Sources`.
    Plagiarism Agent sẽ dùng các tài liệu này để đối soát đạo văn.
    Gọi endpoint này nhiều lần để upload nhiều file.
    """
    try:
        raw_bytes = await file.read()
        filename     = file.filename or "document"
        content_type = file.content_type or "application/octet-stream"
        title = filename.replace(".pdf","").replace(".docx","").replace(".doc","").replace(".txt","")

        logger.info(f"[Plagiarism Ingest] Đang xử lý: {filename} ({len(raw_bytes)} bytes)")

        # 1️⃣ Upload lên MinIO (lưu trữ file gốc)
        minio_object = f"{source_type}/{filename}"
        minio_url = minio_client.upload_bytes(
            bucket_name="academic-sources",
            object_name=minio_object,
            data=raw_bytes,
            content_type=content_type,
        )
        logger.info(f"[Plagiarism Ingest] MinIO: {minio_url or 'FAILED'}")

        # 2️⃣ Embed vào ChromaDB (vector matching)
        outcome = quick_ingest(
            collection_name=settings.COLLECTION_ACADEMIC,
            source=f"academic/{source_type}/{filename}",
            doc_type="academic_source",
            raw_bytes=raw_bytes,
            filename=filename,
            extra_metadata={
                "title":       title,
                "source_type": source_type,
                "author":      author,
                "year":        year,
                "filename":    filename,
                "agent":       "plagiarism",
                "minio_url":   minio_url or "",
                "source_id":   f"academic/{source_type}/{filename}",
            },
            chunk_size=chunk_size,
            chunk_overlap=60,
        )

        if outcome.get("status") == "committed":
            logger.info(f"[Plagiarism Ingest] ✅ {filename} → {outcome.get('chunks_committed')} chunks")
            return {
                "status":          "✅ success",
                "file":            filename,
                "title":           title,
                "chunks_committed": outcome.get("chunks_committed", 0),
                "collection":      settings.COLLECTION_ACADEMIC,
                "minio_url":       minio_url,
                "minio_bucket":    "academic-sources",
                "note": f"File đã lưu tại MinIO và index vào ChromaDB. Plagiarism Agent sẽ đối soát với '{title}'.",
            }
        else:
            raise HTTPException(422, f"Pipeline lỗi: {outcome.get('message', 'unknown')}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[Plagiarism Ingest] Lỗi: {e}")
        raise HTTPException(500, str(e))

@router.post("/chat/stream")
async def check_plagiarism_endpoint(
    query: Optional[str] = Form(None), # Use 'query' for compatibility with frontend generic sender
    file: Optional[UploadFile] = File(None)
):
    """
    Endpoint kiểm tra đạo văn (SSE Streaming).
    Hỗ trợ cả nhập text trực tiếp và upload file (PDF/Docx/Ảnh).
    """
    logger.info("[API] POST /agents/plagiarism/check (Stream)")
    
    async def event_generator():
        try:
            extracted_text = ""
            if file:
                yield f"data: {json.dumps({'type': 'token', 'content': ' đang đọc file... '}, ensure_ascii=False)}\n\n"
                file_bytes = await file.read()
                result = extract_text_from_bytes(file_bytes, file.filename)
                extracted_text = result.get("text", "")
            
            final_text = (extracted_text + "\n" + (query or "")).strip()
            
            if not final_text:
                yield f"data: {json.dumps({'type': 'error', 'message': 'Vui lòng cung cấp nội dung text hoặc file để kiểm tra.'}, ensure_ascii=False)}\n\n"
                return

            yield f"data: {json.dumps({'type': 'token', 'content': ' đang phân tích đạo văn... '}, ensure_ascii=False)}\n\n"
            
            from server.agents.bav_plagiarism_agent import stream_plagiarism_check_agent
            
            # Xóa chữ "đang phân tích đạo văn..." bằng cách đẩy màn hình sạch (nếu cần) hoặc stream đè lên
            
            # Chạy Agent dạng stream
            async for chunk_text in stream_plagiarism_check_agent(final_text):
                yield f"data: {json.dumps({'type': 'token', 'content': chunk_text}, ensure_ascii=False)}\n\n"
                
            yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"Plagiarism agent error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )
