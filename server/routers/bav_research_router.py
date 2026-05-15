"""
API Router cho Agent Nghiên cứu Khoa học + Document Processing.
"""
import json
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends
from fastapi.responses import StreamingResponse
from server.core.security import get_api_key
from pydantic import BaseModel, Field
from typing import Optional, List
from server.agents.bav_research_agent import chat_with_research_agent, stream_research_agent
from server.agents.tools.research_tools import (
    summarize_url_tool,
    create_outline_tool,
    compare_papers_tool,
)
from server.services.document_processor import (
    process_document,
    process_batch,
    get_collection_stats,
)
from server.core.minio_client import minio_client
from server.core.logging_config import setup_logger
from server.core.config import settings

logger = setup_logger("api.bav_research_agent")

router = APIRouter(prefix="/agents/research", tags=["Agent: Research 🔬"])


# =====================================================
# SCHEMAS
# =====================================================
class ChatRequest(BaseModel):
    """Schema cho request chat."""
    query: str
    chat_history: Optional[list[dict]] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "Làm thế nào để viết đề cương nghiên cứu khoa học?",
                "chat_history": [
                    {"role": "user", "content": "Xin chào"},
                    {"role": "assistant", "content": "Xin chào! Tôi là trợ lý nghiên cứu khoa học."}
                ]
            }
        }


class SummarizeUrlRequest(BaseModel):
    url: str = Field(..., description="URL trang web hoặc paper cần tóm tắt")


class OutlineRequest(BaseModel):
    topic: str = Field(..., description="Chủ đề nghiên cứu")
    major: str = Field(default="Tài chính - Ngân hàng", description="Ngành học")


class CompareRequest(BaseModel):
    paper1: str = Field(..., description="Nội dung/abstract của tài liệu 1")
    paper2: str = Field(..., description="Nội dung/abstract của tài liệu 2")


class SourceInfo(BaseModel):
    """Thông tin nguồn tài liệu."""
    type: str = ""          # knowledge_base, web
    title: str = ""
    url: str = ""
    source: str = ""


class ToolCallInfo(BaseModel):
    """Thông tin tool đã gọi."""
    tool: str
    args: dict = {}


class ChatResponse(BaseModel):
    """Schema cho response chat — bao gồm sources và tool calls."""
    response: str
    agent: str = "nghien_cuu"
    status: str = "success"
    sources: list[dict] = Field(default_factory=list, description="Nguồn tài liệu đã tham khảo")
    tool_calls: list[dict] = Field(default_factory=list, description="Danh sách tools đã sử dụng")


class DocumentRequest(BaseModel):
    """Schema cho request xử lý tài liệu từ n8n."""
    content: str = Field(..., description="Nội dung tài liệu (text thô)")
    metadata: Optional[dict] = Field(default=None, description="Metadata: title, author, source_url, tags, year")
    collection_name: str = Field(default=settings.COLLECTION_RESEARCH, description="Tên collection ChromaDB")
    
    class Config:
        json_schema_extra = {
            "example": {
                "content": "Nghiên cứu về tác động của Fintech đến ngân hàng thương mại Việt Nam...",
                "metadata": {
                    "title": "Tác động của Fintech đến NHTM Việt Nam",
                    "author": "Nguyễn Văn A",
                    "source_url": "https://tapchi.hvnh.edu.vn/article/123",
                    "year": "2025",
                    "tags": ["fintech", "ngan_hang", "viet_nam"]
                },
                "collection_name": settings.COLLECTION_RESEARCH
            }
        }


class BatchDocumentRequest(BaseModel):
    """Schema cho request xử lý nhiều tài liệu."""
    documents: list[dict] = Field(..., description="Danh sách {content, metadata}")
    collection_name: str = Field(default=settings.COLLECTION_RESEARCH)


# =====================================================
# CHAT ENDPOINTS
# =====================================================
@router.post("/research/chat", response_model=ChatResponse)
async def chat_research(request: ChatRequest):
    """
    Hỏi đáp với Agent Nghiên cứu Khoa học.
    
    Agent sẽ tự quyết định sử dụng tools phù hợp:
    - **search_knowledge_base**: Tìm tài liệu trong ChromaDB
    - **search_web**: Tìm kiếm trên internet (Google Scholar, ResearchGate...)
    - **summarize_document**: Tóm tắt nội dung dài
    
    Response bao gồm:
    - **response**: Câu trả lời của agent
    - **sources**: Nguồn tài liệu đã tham khảo
    - **tool_calls**: Danh sách tools đã sử dụng
    """
    logger.info(f"[API] POST /agent/research/chat - query: '{request.query[:80]}...'")
    
    try:
        result = await chat_with_research_agent(
            query=request.query,
            chat_history=request.chat_history
        )
        
        return ChatResponse(
            response=result["response"],
            agent="nghien_cuu",
            status="success",
            sources=result.get("sources", []),
            tool_calls=result.get("tool_calls", []),
        )
    except Exception as e:
        logger.error(f"[API] Lỗi xử lý chat: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Lỗi xử lý câu hỏi: {str(e)}"
        )


@router.post("/research/chat/stream")
async def chat_research_stream(request: ChatRequest):
    """
    Streaming chat với Agent Nghiên cứu Khoa học (SSE).
    
    Trả về Server-Sent Events với các event types:
    - `token` — từng token của câu trả lời
    - `tool_start` — agent bắt đầu gọi tool
    - `tool_end` — tool trả về kết quả
    - `sources` — nguồn tài liệu tham khảo
    - `done` — hoàn tất
    """
    logger.info(f"[API] POST /agent/research/chat/stream - query: '{request.query[:80]}'")
    
    async def event_generator():
        try:
            async for event in stream_research_agent(
                query=request.query,
                chat_history=request.chat_history
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.error(f"[API] Stream error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


# =====================================================
# DOCUMENT PROCESSING ENDPOINTS (cho n8n webhook)
# =====================================================
@router.post("/documents/process")
async def process_single_document(request: DocumentRequest):
    """
    Xử lý 1 tài liệu: chunking → embedding → lưu ChromaDB.
    
    Endpoint này được gọi từ n8n webhook sau khi crawl xong dữ liệu.
    
    **Flow n8n:** Crawl web → HTTP Request (POST) tới endpoint này → ChromaDB
    """
    logger.info(f"[API] POST /agent/documents/process - title: '{request.metadata.get('title', 'N/A')[:50] if request.metadata else 'N/A'}'")
    
    try:
        result = await process_document(
            content=request.content,
            metadata=request.metadata,
            collection_name=request.collection_name,
        )
        
        if result["status"] == "error":
            raise HTTPException(status_code=400, detail=result["message"])
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[API] Lỗi xử lý tài liệu: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/process-batch")
async def process_batch_documents(request: BatchDocumentRequest):
    """
    Xử lý nhiều tài liệu cùng lúc (cho n8n batch webhook).
    
    Mỗi item trong `documents` cần: `{"content": "...", "metadata": {...}}`
    """
    logger.info(f"[API] POST /agent/documents/process-batch - {len(request.documents)} docs")
    
    try:
        result = await process_batch(
            documents=request.documents,
            collection_name=request.collection_name,
        )
        return result
        
    except Exception as e:
        logger.error(f"[API] Lỗi xử lý batch: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# INFO ENDPOINTS
# =====================================================
@router.get("/research/info")
async def research_agent_info():
    """Thông tin về Agent Nghiên cứu Khoa học."""
    
    # Lấy stats từ ChromaDB
    kb_stats = get_collection_stats(settings.COLLECTION_RESEARCH)
    
    return {
        "agent_code": "nghien_cuu",
        "agent_name": "Nghiên Cứu Khoa Học",
        "description": "Hỗ trợ tìm kiếm tài liệu, paper và phương pháp nghiên cứu",
        "category": "hoc_thuat",
        "architecture": "LangGraph ReAct Agent",
        "tools": [
            {"name": "search_knowledge_base", "description": "Tìm kiếm trong ChromaDB"},
            {"name": "search_web", "description": "Tìm kiếm trên internet (Tavily)"},
            {"name": "summarize_document", "description": "Tóm tắt tài liệu"},
            {"name": "summarize_url_tool", "description": "Tóm tắt trang web/paper từ URL"},
            {"name": "create_outline_tool", "description": "Tạo đề cương nghiên cứu khoa học"},
            {"name": "compare_papers_tool", "description": "So sánh 2 tài liệu/paper"},
        ],
        "knowledge_base": kb_stats,
        "capabilities": [
            "Tìm kiếm tài liệu nghiên cứu (nội bộ + web)",
            "Hướng dẫn phương pháp nghiên cứu",
            "Tư vấn đề tài nghiên cứu",
            "Tóm tắt trang web/paper từ URL",
            "Tạo đề cương nghiên cứu khoa học",
            "So sánh 2 papers học thuật",
            "Tóm tắt papers & tài liệu",
            "Giải thích khái niệm nghiên cứu",
        ]
    }


# =====================================================
# ENDPOINTS CHO 3 TOOLS MỚI
# =====================================================

@router.post("/tools/summarize")
async def summarize_url_endpoint(request: SummarizeUrlRequest):
    """Tóm tắt nội dung một trang web hoặc paper theo URL."""
    logger.info(f"[API] POST /agents/research/tools/summarize - URL: {request.url[:80]}")
    try:
        result = summarize_url_tool.invoke({"url": request.url})
        return {"status": "success", "url": request.url, "summary": result}
    except Exception as e:
        logger.error(f"[API] summarize-url lỗi: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tools/outline")
async def create_outline_endpoint(request: OutlineRequest):
    """Tạo đề cương nghiên cứu khoa học từ chủ đề."""
    logger.info(f"[API] POST /agents/research/tools/outline - Topic: {request.topic[:60]}")
    try:
        result = create_outline_tool.invoke({"topic": request.topic, "major": request.major})
        return {"status": "success", "topic": request.topic, "major": request.major, "outline": result}
    except Exception as e:
        logger.error(f"[API] outline lỗi: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tools/compare")
async def compare_papers_endpoint(request: CompareRequest):
    """So sánh chi tiết 2 bài báo/tài liệu nghiên cứu."""
    logger.info(f"[API] POST /agents/research/tools/compare - paper1: {len(request.paper1)} chars, paper2: {len(request.paper2)} chars")
    try:
        result = compare_papers_tool.invoke({"paper1": request.paper1, "paper2": request.paper2})
        return {"status": "success", "comparison": result}
    except Exception as e:
        logger.error(f"[API] compare lỗi: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# =====================================================
# ADMIN: Upload tài liệu NCKH vào ChromaDB
# =====================================================
@router.post("/admin/ingest", summary="[Admin] Upload bài báo/đề tài NCKH vào ChromaDB")
async def ingest_research_document(
    file: UploadFile = File(..., description="File PDF/DOCX bài báo, đề tài, paper NCKH"),
    title: str = Form("", description="Tiêu đề bài báo / đề tài (nếu biết)"),
    author: str = Form("", description="Tên tác giả"),
    year: str = Form("", description="Năm công bố"),
    topic: str = Form("general", description="Chủ đề: fintech / ngan_hang / kinh_te / cong_nghe / ..."),
    doc_type: str = Form("research_paper", description="Loại: research_paper / de_tai / tap_chi / luan_van"),
    chunk_size: int = Form(800),
    api_key: str = Depends(get_api_key)
):
    """
    Upload tài liệu NCKH vào ChromaDB `BAV_Research_Papers`.
    Research Agent sẽ sử dụng để hỗ trợ sinh viên tìm tài liệu nghiên cứu.

    Hỗ trợ: PDF, DOCX, TXT.
    """
    try:
        from server.services.data_pipeline import quick_ingest

        raw_bytes    = await file.read()
        filename     = file.filename or "document"
        content_type = file.content_type or "application/octet-stream"
        doc_title    = title or filename.replace(".pdf","").replace(".docx","").replace(".doc","").replace(".txt","")

        logger.info(f"[Research Ingest] Đang xử lý: {filename} ({len(raw_bytes)} bytes)")

        # 1️⃣ Upload lên MinIO (lưu trữ file gốc)
        minio_object = f"{topic}/{filename}"
        minio_url = minio_client.upload_bytes(
            bucket_name="research-papers",
            object_name=minio_object,
            data=raw_bytes,
            content_type=content_type,
        )
        logger.info(f"[Research Ingest] MinIO: {minio_url or 'FAILED'}")

        # 2️⃣ Embed vào ChromaDB (vector search)
        outcome = quick_ingest(
            collection_name=settings.COLLECTION_RESEARCH,
            source=f"research/{topic}/{filename}",
            doc_type=doc_type,
            raw_bytes=raw_bytes,
            filename=filename,
            extra_metadata={
                "title":     doc_title,
                "author":    author,
                "year":      year,
                "topic":     topic,
                "doc_type":  doc_type,
                "filename":  filename,
                "agent":     "research",
                "minio_url": minio_url or "",
            },
            chunk_size=chunk_size,
            chunk_overlap=100,
        )

        if outcome.get("status") == "committed":
            logger.info(f"[Research Ingest] ✅ {filename} → {outcome.get('chunks_committed')} chunks")
            return {
                "status":          "✅ success",
                "file":            filename,
                "title":           doc_title,
                "chunks_committed": outcome.get("chunks_committed", 0),
                "collection":      settings.COLLECTION_RESEARCH,
                "minio_url":       minio_url,
                "minio_bucket":    "research-papers",
                "note": "File đã lưu tại MinIO và được index vào ChromaDB.",
            }
        else:
            raise HTTPException(422, f"Pipeline lỗi: {outcome.get('message', 'unknown')}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[Research Ingest] Lỗi: {e}")
        raise HTTPException(500, str(e))
