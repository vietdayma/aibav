"""
API Router cho BAV Regulation Agent - Hỏi đáp quy chế HVNH.
Endpoints:
- POST /agents/regulation/chat                          - hỏi đáp quy chế
- POST /agents/regulation/documents/ingest              - nhập tài liệu (gọi từ n8n)
- GET  /agents/regulation/documents/info                - thống kê knowledge base
- POST /agents/regulation/admin/deep-crawl-regulations  - deep crawl trang listing → PDF → index
- POST /agents/regulation/admin/notify-new-docs         - gửi Telegram thông báo tài liệu mới
"""
import asyncio
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional
from server.services.embedding_engine import (
    ingest_text_to_collection
)


from server.agents.bav_regulation_agent import chat_with_regulation_agent, REGULATION_COLLECTION
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("api.bav_regulation")

router = APIRouter(prefix="/agents/regulation", tags=["Agent: Regulation 📋"])


# =====================================================
# SCHEMAS
# =====================================================
class ChatRequest(BaseModel):
    query: str
    chat_history: Optional[list[dict]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "query": "Quy định điểm số để được xét học bổng khuyến khích học tập là gì?",
                "chat_history": []
            }
        }


class IngestRequest(BaseModel):
    """Nhận tài liệu từ n8n để nhúng vào ChromaDB."""
    content: str = Field(..., description="Nội dung văn bản quy chế (text/markdown)")
    source: str = Field(..., description="Tên file hoặc URL nguồn")
    title: str = Field(default="", description="Tiêu đề tài liệu")
    page: str = Field(default="", description="Số trang hoặc chương mục")
    doc_type: str = Field(default="quy_che", description="Loại tài liệu: quy_che, thong_bao, quy_dinh")
    raw_file_path: Optional[str] = Field(default=None, description="Đường dẫn file thô trên server")
    processed_file_path: Optional[str] = Field(default=None, description="Đường dẫn file processed trên server")


# =====================================================
# ENDPOINTS
# =====================================================
@router.post("/chat")
async def chat(request: ChatRequest):
    """Hỏi đáp về quy chế, chính sách của Học viện Ngân hàng."""
    logger.info(f"[API] POST /agents/regulation/chat - Query: {request.query[:80]}")
    try:
        result = await chat_with_regulation_agent(
            query=request.query,
            chat_history=request.chat_history
        )
        return {
            "status": "success",
            "response": result["response"],
            "sources": result["sources"],
            "tool_calls": result["tool_calls"],
        }
    except Exception as e:
        logger.error(f"[API] chat lỗi: {e}")
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống: {str(e)}")


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """SSE streaming: Hỏi đáp quy chế — true token-by-token streaming."""
    logger.info(f"[API] POST /agents/regulation/chat/stream - Query: {request.query[:80]}")

    from server.agents.bav_regulation_agent import stream_regulation_agent
    
    async def event_generator():
        try:
            async for event in stream_regulation_agent(
                query=request.query,
                chat_history=request.chat_history
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.error(f"[API] stream regulation error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )



# ──────────────────────────────────────────────────────────────────
# MULTI-FORMAT FILE INGEST — PDF, DOCX, DOC, PPTX, HTML, TXT
# Nhận URL file từ n8n → detect format → extract text → index ChromaDB
# ──────────────────────────────────────────────────────────────────
class IngestFileRequest(BaseModel):
    file_url: str = Field(
        ...,
        description="URL trực tiếp đến file (pdf, docx, doc, pptx, html...)",
        alias="pdf_url",  # alias để tương thích với n8n đang dùng 'pdf_url'
    )
    source: str = Field(default="", description="URL trang chứa file (cho metadata)")
    doc_type: str = Field(default="quy_che", description="Loại: quy_che, thong_bao, hoc_bong...")
    title: str = Field(default="", description="Tiêu đề tài liệu")
    filename_hint: str = Field(default="", description="Tên file nếu URL không có extension")

    model_config = {"populate_by_name": True}


@router.post(
    "/documents/ingest-file",
    summary="[n8n → FastAPI] Download file (PDF/DOCX/PPTX/HTML/DOC) + Extract + Index ChromaDB",
    description="""
Endpoint tổng quát — tự động nhận diện định dạng và extract text:

| Format | Thư viện | Ghi chú |
|--------|----------|---------|
| `.pdf` | pdfplumber | Text-based PDF |
| `.docx` | python-docx | Word 2007+ |
| `.doc` | mammoth | Word 97-2003 (legacy) |
| `.pptx` | python-pptx | PowerPoint |
| `.html/.htm` | BeautifulSoup4 | Tự strip nav/footer |
| `.txt/.md` | built-in | Đọc trực tiếp |

**n8n body (`has_file == true` switch):**
```json
{
  "pdf_url":  "{{ $json.file_url }}",
  "source":   "{{ $json.source_url }}",
  "doc_type": "quy_che",
  "title":    "{{ $json.title }}"
}
```
    """,
)
@router.post("/documents/ingest-pdf", include_in_schema=False)  # backward-compat alias
async def ingest_file(request: IngestFileRequest):
    """
    Pipeline:
    1. Download file từ URL (httpx async, max 30s)
    2. Detect format → extract text (file_parser.py)
    3. Validate text không rỗng
    4. Chunk → embed → upsert ChromaDB (settings.COLLECTION_KNOWLEDGE)
    """
    import httpx
    from server.services.file_parser import extract_text_from_bytes, detect_format

    file_url = request.file_url
    logger.info(f"[API] POST /documents/ingest-file - url: {file_url[:80]}")

    # ── Bước 1: Download ────────────────────────────────────────
    try:
        async with httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (BAV-RAG-Agent/1.0)"},
        ) as client:
            resp = await client.get(file_url)
            resp.raise_for_status()
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Không tải được file: HTTP {e.response.status_code}")
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Timeout khi tải file (>30s)")

    if len(resp.content) < 100:
        raise HTTPException(status_code=422, detail="File quá nhỏ hoặc rỗng")

    # ── Bước 2: Extract text ────────────────────────────────────
    content_type = resp.headers.get("content-type", "")
    # Ưu tiên filename_hint, rồi path của URL, rồi Content-Type
    filename = request.filename_hint or file_url.split("?")[0].split("/")[-1] or "file.bin"
    parsed = extract_text_from_bytes(resp.content, filename, content_type)

    if not parsed["ok"]:
        raise HTTPException(
            status_code=422,
            detail=f"Không extract được text từ {parsed['format'].upper()}: {parsed.get('error', 'empty content')}. "
                   f"PDF scan ảnh cần OCR, DOC cũ cần convert."
        )

    full_text = parsed["text"]
    if len(full_text.strip()) < 50:
        raise HTTPException(status_code=422, detail="Nội dung extract quá ngắn (<50 ký tự)")

    # ── Bước 3: Index ChromaDB ──────────────────────────────────
    source = request.source or file_url
    chunk_count = ingest_text_to_collection(
        collection_name=settings.COLLECTION_KNOWLEDGE,
        text=full_text,
        source=source,
        extra_metadata={
            "doc_type": request.doc_type,
            "title": request.title or filename,
            "file_url": file_url,
            "file_format": parsed["format"],
            "pages": str(parsed["pages"]),
        },
        chunk_size=600,
        chunk_overlap=80,
    )

    logger.info(
        f"[ingest-file] OK | format={parsed['format']} | pages={parsed['pages']} | "
        f"chars={parsed['char_count']} → {chunk_count} chunks | source={source[:60]}"
    )
    return {
        "status": "ok",
        "file_url": file_url,
        "format": parsed["format"],
        "pages_extracted": parsed["pages"],
        "char_count": parsed["char_count"],
        "chunks_indexed": chunk_count,
        "collection": settings.COLLECTION_KNOWLEDGE,
    }



@router.post("/documents/ingest", summary="[n8n → FastAPI] Nhận văn bản text/markdown → index ChromaDB")
async def ingest_document(request: IngestRequest):
    """
    Nhận tài liệu quy chế từ n8n:
    1. Clean noise (regex)
    2. Chunk text
    3. Embed + Upsert vào ChromaDB (embedding_engine)
    4. Lưu metadata vào PostgreSQL
    """
    logger.info(f"[API] POST /agents/regulation/documents/ingest - source: {request.source}, {len(request.content)} chars")
    
    if len(request.content.strip()) < 50:
        raise HTTPException(status_code=400, detail="Nội dung tài liệu quá ngắn (< 50 ký tự)")
    
    try:
        from server.services.data_cleaner import clean_text_to_markdown_regex
        logger.info(f"[API] Bắt đầu làm sạch dữ liệu với Regex cho source: {request.source}")
        
        cleaned_content = clean_text_to_markdown_regex(
            raw_text=request.content, 
            doc_type=request.doc_type
        )
        
        if cleaned_content == "ERROR_NO_CORE_CONTENT":
            raise HTTPException(status_code=400, detail="Nội dung không có giá trị, đã bị LLM loại bỏ hoàn toàn.")
            
        if not cleaned_content:
            cleaned_content = request.content # Fallback

        # Dùng embedding engine thống nhất — clean → chunk → embed → upsert ChromaDB
        chunk_count = ingest_text_to_collection(
            collection_name=settings.COLLECTION_KNOWLEDGE,
            text=cleaned_content,
            source=request.source,
            extra_metadata={
                "title": request.title,
                "page": request.page,
                "doc_type": request.doc_type,
            },
        )
        if chunk_count == 0:
            raise HTTPException(status_code=400, detail="Không index được document (nội dung quá ngắn sau khi clean)")
        
        logger.info(f"[Ingest] Embedded {chunk_count} chunks từ '{request.source}'")

        # Lưu metadata vào PostgreSQL (tuỳ chọn — không block)
        try:
            from server.core.database import SessionLocal
            from server.models.documents import Document
            db = SessionLocal()
            existing = db.query(Document).filter(Document.source_url == request.source).first()
            if existing:
                existing.content = request.content[:50000]
                existing.processing_status = "done"
                existing.chunk_count = chunk_count
                existing.chroma_collection = settings.COLLECTION_KNOWLEDGE
            else:
                db.add(Document(
                    title=request.title or request.source,
                    content=request.content[:50000],
                    doc_type=request.doc_type,
                    source_url=request.source,
                    language="vi",
                    processing_status="done",
                    chunk_count=chunk_count,
                    chroma_collection=settings.COLLECTION_KNOWLEDGE,
                    raw_file_path=request.raw_file_path,
                    processed_file_path=request.processed_file_path
                ))
            db.commit()
        except Exception as db_err:
            logger.warning(f"[Ingest] PostgreSQL lưu metadata thất bại (non-critical): {db_err}")
        finally:
            db.close()

        return {
            "status": "ok",
            "source": request.source,
            "chunks_indexed": chunk_count,
            "collection": settings.COLLECTION_KNOWLEDGE,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[Ingest] Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))





@router.get("/documents/info")
async def get_info():
    """Thống kê knowledge base quy chế hiện tại."""
    try:
        client = chromadb.HttpClient(
            host=settings.CHROMA_DB_HOST,
            port=settings.CHROMA_DB_PORT
        )
        
        try:
            collection = client.get_collection(name=REGULATION_COLLECTION)
            count = collection.count()
            status = "ready" if count > 0 else "empty"
        except Exception:
            count = 0
            status = "not_created"
        
        return {
            "agent": "BAV Regulation Agent",
            "collection": REGULATION_COLLECTION,
            "status": status,
            "document_chunks": count,
            "tools": [
                {"name": "search_regulation", "description": "Tra cứu điều khoản quy chế HVNH"},
            ],
            "ingest_endpoint": "POST /agents/regulation/documents/ingest",
            "note": "Gọi endpoint /documents/ingest để nạp tài liệu quy chế từ n8n pipeline",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ══════════════════════════════════════════════════════════════
# ADMIN: Crawl tất cả HVNH URLs → index ChromaDB — 1 lần setup
# Sau đó n8n Schedule Trigger gọi endpoint này mỗi ngày/tuần
# ══════════════════════════════════════════════════════════════
@router.post(
    "/admin/crawl-all",
    summary="[Admin / n8n Schedule] Crawl toàn bộ HVNH URLs → index ChromaDB",
    description="""
**Dùng để:**
1. Seed lần đầu toàn bộ `hvnh_knowledge_base`
2. n8n Schedule Trigger gọi mỗi ngày để cập nhật tự động

**n8n Schedule node config:**
- Trigger: Every day at 02:00 AM
- HTTP Request: POST `{NGROK}/api/v1/agents/regulation/admin/crawl-all`
- Body: `{"max_priority": 2}`

**Kết quả trả về:** summary từng URL — indexed / skipped / failed
    """,
)
async def crawl_all_hvnh(
    max_priority: int = 2,    # chỉ crawl priority 1 & 2
    dry_run: bool = False,    # True = chỉ liệt kê URLs, không crawl thật
    crawl_files: bool = True, # True = cũng crawl PDF/DOCX/PPTX bên trong trang
):
    """
    Pipeline Deep Crawl:
    1. Đọc HVNH_CRAWL_URLS từ hvnh_urls.py (filter theo max_priority)
    2. Fetch từng URL via httpx → extract surface text
    3. Detect PDF/DOCX/PPTX links trong HTML
    4. Download từng file → extract text via file_parser
    5. Index tất cả vào ChromaDB (hvnh_knowledge_base)
    """
    import httpx, re
    from server.data.hvnh_urls import HVNH_CRAWL_URLS
    from server.services.file_parser import extract_text_from_bytes

    # Regex tìm tất cả file hỗ trợ trong HTML anchor tags
    FILE_LINK_RE = re.compile(
        r'href=["\']([^"\']*\.(?:pdf|docx|doc|pptx|ppt)(?:\?[^"\']*)?)["\']',
        re.IGNORECASE,
    )
    HVNH_BASE = "https://hvnh.edu.vn"

    urls_to_crawl = sorted(
        [u for u in HVNH_CRAWL_URLS if u["priority"] <= max_priority],
        key=lambda x: x["priority"],
    )

    if dry_run:
        return {
            "dry_run": True,
            "total_urls": len(urls_to_crawl),
            "crawl_files_enabled": crawl_files,
            "urls": [{"url": u["url"], "doc_type": u["doc_type"], "priority": u["priority"]}
                     for u in urls_to_crawl],
        }

    results = []
    pdf_results = []
    success = skip = fail = 0
    pdf_indexed = pdf_fail = 0

    async with httpx.AsyncClient(
        timeout=30.0,
        follow_redirects=True,
        headers={"User-Agent": "Mozilla/5.0 (BAV-RAG-DeepCrawl/1.0)"},
    ) as client:

        for entry in urls_to_crawl:
            url = entry["url"]
            result_entry = {"url": url, "doc_type": entry["doc_type"], "status": ""}

            try:
                # ── Bước 1: Fetch page HTML ──────────────────────
                resp = await client.get(url)
                resp.raise_for_status()
                content_type = resp.headers.get("content-type", "").lower()
                raw_html = resp.content

                # ── Bước 2: Extract surface text ─────────────────
                parsed = extract_text_from_bytes(
                    raw_html,
                    filename=url.split("?")[0].split("/")[-1] or "page.html",
                    content_type=content_type,
                )
                text = parsed.get("text", "")
                if text and len(text.strip()) >= 150:
                    ingest_text_to_collection(
                        collection_name=settings.COLLECTION_KNOWLEDGE,
                        text=text[:60000],
                        source=url,
                        extra_metadata={"doc_type": entry["doc_type"], "title": entry["title"]},
                        chunk_size=600, chunk_overlap=80,
                    )
                    result_entry.update({"status": "indexed", "surface_chars": len(text)})
                    success += 1
                else:
                    result_entry.update({"status": "skipped", "reason": f"too short ({len(text)} chars)"})
                    skip += 1

                # ── Bước 3: Detect file links (PDF/DOCX/PPTX) ────
                if crawl_files:
                    html_str = raw_html.decode("utf-8", errors="ignore")
                    found_links = FILE_LINK_RE.findall(html_str)
                    # Normalize relative links → absolute
                    abs_links = []
                    for lnk in found_links:
                        if lnk.startswith("http"):
                            abs_links.append(lnk)
                        elif lnk.startswith("/"):
                            abs_links.append(HVNH_BASE + lnk)
                    abs_links = list(dict.fromkeys(abs_links))  # de-dup

                    result_entry["files_found"] = len(abs_links)

                    # ── Bước 4: Download & index từng file ─────────
                    for file_url in abs_links[:10]:  # tối đa 10 files/trang
                        fname = file_url.split("?")[0].split("/")[-1] or "doc.pdf"
                        try:
                            fw = await client.get(file_url)
                            fw.raise_for_status()
                            fct = fw.headers.get("content-type", "")
                            fparsed = extract_text_from_bytes(fw.content, fname, fct)
                            ftext = fparsed.get("text", "")

                            if ftext and len(ftext.strip()) >= 100:
                                fc = ingest_text_to_collection(
                                    collection_name=settings.COLLECTION_KNOWLEDGE,
                                    text=ftext[:60000],
                                    source=file_url,
                                    extra_metadata={
                                        "doc_type": entry["doc_type"],
                                        "title": fname,
                                        "file_format": fparsed.get("format", ""),
                                        "parent_url": url,
                                    },
                                    chunk_size=600, chunk_overlap=80,
                                )
                                pdf_results.append({"file": fname, "format": fparsed.get("format"), "chunks": fc, "status": "indexed"})
                                pdf_indexed += 1
                            else:
                                pdf_results.append({"file": fname, "status": "skipped", "reason": "empty or scan"})

                        except Exception as fe:
                            pdf_results.append({"file": fname, "status": "failed", "reason": str(fe)[:80]})
                            pdf_fail += 1

                        await asyncio.sleep(0.3)

            except httpx.HTTPStatusError as e:
                result_entry.update({"status": "failed", "reason": f"HTTP {e.response.status_code}"})
                fail += 1
            except Exception as e:
                result_entry.update({"status": "failed", "reason": str(e)[:100]})
                fail += 1

            results.append(result_entry)
            await asyncio.sleep(0.5)

    # Total ChromaDB count
    try:
        from server.services.embedding_engine import get_chroma_client
        cc = get_chroma_client().get_collection(settings.COLLECTION_KNOWLEDGE).count()
    except Exception:
        cc = -1

    logger.info(
        f"[crawl-all] Done | pages: {success} indexed, {skip} skipped, {fail} failed"
        f" | files: {pdf_indexed} indexed, {pdf_fail} failed | total_chunks={cc}"
    )

    return {
        "status": "done",
        "summary": {
            "pages_indexed": success,
            "pages_skipped": skip,
            "pages_failed": fail,
            "files_indexed": pdf_indexed,
            "files_failed": pdf_fail,
        },
        "knowledge_base_total_chunks": cc,
        "page_results": results,
        "file_results": pdf_results,
    }


# ══════════════════════════════════════════════════════════════
# DEEP CRAWL: Listing page → Article detail → PDF/DOCX → Index
# Gọi bởi n8n Schedule (mỗi 12h) để detect tài liệu mới
# ══════════════════════════════════════════════════════════════
class DeepCrawlRequest(BaseModel):
    listing_url: str = Field(
        default="https://hvnh.edu.vn/pdt/vn/qdhvnh",
        description="URL trang listing văn bản quy định"
    )
    doc_type: str = Field(default="quy_che", description="Loại tài liệu để gán metadata")
    max_articles: int = Field(default=30, ge=1, le=100)
    dry_run: bool = Field(default=False, description="True = chỉ liệt kê, không index")


@router.post(
    "/admin/deep-crawl-regulations",
    summary="[n8n Schedule] Deep crawl trang listing → vào từng bài → tải PDF → index ChromaDB",
    description="""
Pipeline 2 cấp:
1. Fetch trang listing (vd: /pdt/vn/qdhvnh)
2. Tìm tất cả link 'Tại đây' (cột Xem văn bản)
3. Mỗi link:
   - Nếu PDF/DOCX → download trực tiếp
   - Nếu HTML → vào trong → tìm file đính kèm
4. Dedup theo source_url trong PostgreSQL
5. Index ChromaDB + lưu PostgreSQL
6. Trả về danh sách tài liệu MỚI (để n8n gửi Telegram)
    """
)
async def deep_crawl_regulations(request: DeepCrawlRequest):
    from server.services.deep_crawl_regulation import deep_crawl_regulation_listing
    logger.info(
        f"[API] POST /admin/deep-crawl-regulations - url={request.listing_url[:60]} "
        f"dry_run={request.dry_run}"
    )
    try:
        result = await deep_crawl_regulation_listing(
            listing_url=request.listing_url,
            doc_type=request.doc_type,
            max_articles=request.max_articles,
            dry_run=request.dry_run,
        )
        return result
    except Exception as e:
        logger.error(f"[API] deep-crawl-regulations error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════
# TELEGRAM NOTIFICATION
# n8n gọi sau khi crawl xong nếu new_docs > 0
# ══════════════════════════════════════════════════════════════
class TelegramNotifyRequest(BaseModel):
    new_docs: list[dict] = Field(..., description="Danh sách tài liệu mới [{title, url, date}]")
    bot_token: Optional[str] = Field(default=None, description="Telegram Bot Token (override .env)")
    chat_id: Optional[str] = Field(default=None, description="Telegram Chat ID (override .env)")


@router.post(
    "/admin/notify-new-docs",
    summary="[n8n] Gửi thông báo Telegram khi có tài liệu mới",
)
async def notify_new_docs(request: TelegramNotifyRequest):
    """
    Gửi tin nhắn Telegram liệt kê các văn bản mới được index.
    Cấu hình: thêm TELEGRAM_BOT_TOKEN và TELEGRAM_CHAT_ID vào .env
    """
    import httpx as _httpx
    import os

    token = request.bot_token or os.getenv("TELEGRAM_BOT_TOKEN", "")
    chat_id = request.chat_id or os.getenv("TELEGRAM_CHAT_ID", "")

    if not token or not chat_id:
        raise HTTPException(
            status_code=400,
            detail="Thiếu TELEGRAM_BOT_TOKEN hoặc TELEGRAM_CHAT_ID. Thêm vào .env hoặc truyền vào request."
        )

    if not request.new_docs:
        return {"status": "skipped", "reason": "Không có tài liệu mới"}

    # Compose message
    lines = [f"📚 *[HV Ngân Hàng] {len(request.new_docs)} văn bản mới*\n"]
    for i, doc in enumerate(request.new_docs[:20], 1):  # tối đa 20 dòng
        title = doc.get("title", "Không có tiêu đề")[:100]
        url = doc.get("url", "")
        date = doc.get("date", "")
        date_str = f" _{date}_" if date else ""
        lines.append(f"{i}\. [{title}]({url}){date_str}")

    lines.append(f"\n⏰ Kiểm tra lúc: {datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M UTC')}")
    message = "\n".join(lines)

    tg_url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "MarkdownV2",
        "disable_web_page_preview": False,
    }

    try:
        async with _httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(tg_url, json=payload)
            resp.raise_for_status()
            logger.info(f"[API] Telegram notify sent: {len(request.new_docs)} docs")
            return {"status": "sent", "docs_notified": len(request.new_docs), "telegram_response": resp.json()}
    except Exception as e:
        logger.error(f"[API] Telegram notify failed: {e}")
        raise HTTPException(status_code=502, detail=f"Telegram API lỗi: {str(e)}")


# ══════════════════════════════════════════════════════════════
# DEEP CRAWL ALL: Crawl TẤT CẢ URL từ HVNH_CRAWL_URLS
# Gọi bởi n8n Schedule — 1 node duy nhất crawl full hệ thống
# ══════════════════════════════════════════════════════════════
class DeepCrawlAllRequest(BaseModel):
    priority: Optional[int] = Field(
        default=None,
        description="Lọc theo priority (1=cao, 2=trung, 3=thấp). None = crawl tất cả"
    )
    max_articles_per_page: int = Field(default=20, ge=1, le=50)
    dry_run: bool = Field(default=False, description="True = chỉ liệt kê, không index")
    doc_types: Optional[list[str]] = Field(
        default=None,
        description="Chỉ crawl những doc_type này. None = tất cả"
    )


@router.post(
    "/admin/deep-crawl-all",
    summary="[n8n Schedule] Crawl TẤT CẢ trang HVNH — tự động đọc từ hvnh_urls.py",
    description="""
Pipeline tổng hợp:
1. Đọc toàn bộ HVNH_CRAWL_URLS từ hvnh_urls.py
2. Lọc theo priority / doc_types nếu có
3. Crawl từng listing page → article → PDF → index ChromaDB + PostgreSQL
4. Trả về tổng hợp tất cả tài liệu mới thuộc mọi agent

Dùng cho n8n Schedule Trigger duy nhất (thay vì nhiều node riêng lẻ).
    """
)
async def deep_crawl_all(request: DeepCrawlAllRequest):
    from server.services.deep_crawl_regulation import deep_crawl_regulation_listing
    from server.data.hvnh_urls import HVNH_CRAWL_URLS

    # Lọc danh sách URL theo tham số
    urls_to_crawl = HVNH_CRAWL_URLS

    if request.priority is not None:
        urls_to_crawl = [u for u in urls_to_crawl if u["priority"] == request.priority]

    if request.doc_types:
        urls_to_crawl = [u for u in urls_to_crawl if u["doc_type"] in request.doc_types]

    logger.info(
        f"[API] POST /admin/deep-crawl-all — {len(urls_to_crawl)} URLs to crawl "
        f"| dry_run={request.dry_run}"
    )

    all_new_docs = []
    total_indexed = 0
    total_skipped = 0
    total_failed = 0
    page_results = []

    for url_entry in urls_to_crawl:
        listing_url = url_entry["url"]
        doc_type = url_entry["doc_type"]
        title = url_entry.get("title", listing_url)

        logger.info(f"[DeepCrawlAll] Crawling: {title} ({listing_url[:60]})")

        try:
            result = await deep_crawl_regulation_listing(
                listing_url=listing_url,
                doc_type=doc_type,
                max_articles=request.max_articles_per_page,
                dry_run=request.dry_run,
            )

            new_docs = result.get("new_docs", [])
            all_new_docs.extend(new_docs)
            total_indexed += result.get("total_new", 0)
            total_skipped += result.get("total_skipped", 0)
            total_failed += result.get("total_failed", 0)

            page_results.append({
                "page_title": title,
                "listing_url": listing_url,
                "doc_type": doc_type,
                "new_docs_count": len(new_docs),
                "skipped": result.get("total_skipped", 0),
                "status": result.get("status", "done"),
            })

            # Delay giữa các trang để tránh bị block
            import asyncio as _asyncio
            await _asyncio.sleep(1.0)

        except Exception as e:
            logger.error(f"[DeepCrawlAll] Failed: {listing_url[:60]} — {e}")
            page_results.append({
                "page_title": title,
                "listing_url": listing_url,
                "doc_type": doc_type,
                "status": "error",
                "error": str(e)[:100],
            })

    logger.info(
        f"[DeepCrawlAll] Done | pages={len(urls_to_crawl)} | "
        f"new={total_indexed} | skipped={total_skipped} | failed={total_failed}"
    )

    return {
        "status": "done",
        "total_pages_crawled": len(urls_to_crawl),
        "total_new": total_indexed,
        "total_skipped": total_skipped,
        "total_failed": total_failed,
        "new_docs": all_new_docs,
        "page_summary": page_results,
    }

