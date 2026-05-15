# Skill 05 — FastAPI Router Convention

> Mọi router trong `server/routers/` phải tuân theo pattern này.
> Đặc biệt: SSE streaming endpoint là chuẩn giao tiếp chính với React frontend.

---

## 1. Router Template Chuẩn

### File: `server/routers/bav_{domain}_router.py`

```python
"""
BAV {Domain} Router — REST endpoints + SSE streaming cho {Domain} Agent.
"""
import json
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional

from server.core.security import require_admin, get_api_key
from server.core.logging_config import setup_logger
from server.agents.bav_{domain}_agent import (
    chat_with_{domain}_agent,
    stream_{domain}_agent,
)

logger = setup_logger("router.{domain}")

router = APIRouter(
    prefix="/agents/{domain-slug}",   # Ví dụ: /agents/regulation
    tags=["{Domain} Agent"],          # Ví dụ: ["Regulation Agent"]
)


# ── Pydantic Request/Response Models ────────────────────────────────────────
class ChatRequest(BaseModel):
    query: str
    chat_history: Optional[list[dict]] = []
    major_code: Optional[str] = None    # Thêm nếu agent cần

class ChatResponse(BaseModel):
    response: str
    sources: list[dict] = []
    tool_calls: list[dict] = []


# ── 1. Info Endpoint (Public) ─────────────────────────────────────────────
@router.get("/info", summary="Agent information")
async def get_agent_info():
    """Trả về thông tin cơ bản về agent — Public, không cần auth."""
    return {
        "agent": "{domain}",
        "description": "{Mô tả chức năng agent}",
        "capabilities": [
            "{capability_1}",
            "{capability_2}",
        ],
        "status": "active",
    }


# ── 2. Non-streaming Chat (cho testing/n8n) ───────────────────────────────
@router.post("/chat", response_model=ChatResponse, summary="Chat (non-streaming)")
async def chat_endpoint(request: ChatRequest):
    """
    Chat endpoint không streaming — phù hợp cho:
    - Testing & debugging
    - n8n automation workflows
    - Clients không hỗ trợ SSE
    """
    logger.info(f"[/chat] Query: '{request.query[:80]}'")
    
    try:
        result = await chat_with_{domain}_agent(
            query=request.query,
            chat_history=request.chat_history,
        )
        return ChatResponse(**result)
    except Exception as e:
        logger.error(f"[/chat] Error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent error: {str(e)}"
        )


# ── 3. SSE Streaming Chat (Main frontend endpoint) ────────────────────────
@router.post("/chat/stream", summary="Chat SSE streaming (main)")
async def stream_chat_endpoint(request: ChatRequest):
    """
    SSE Streaming endpoint — React frontend sử dụng endpoint này.
    
    Event format (JSON per line):
    - {"type": "token", "content": "..."} — LLM token
    - {"type": "tool_start", "tool": "...", "args": {...}} — Tool bắt đầu
    - {"type": "tool_end", "tool": "..."} — Tool kết thúc
    - {"type": "sources", "sources": [...]} — Danh sách nguồn
    - {"type": "done", "tool_calls": [...]} — Kết thúc stream
    - {"type": "error", "message": "..."} — Lỗi
    """
    logger.info(f"[/chat/stream] Query: '{request.query[:80]}'")
    
    async def event_generator():
        try:
            async for event in stream_{domain}_agent(
                query=request.query,
                chat_history=request.chat_history,
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.error(f"[/chat/stream] Error: {e}")
            error_event = {"type": "error", "message": str(e)}
            yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # Disable Nginx buffering
            "Connection": "keep-alive",
        }
    )


# ── 4. Document Ingest (Protected by API Key — n8n calls) ─────────────────
@router.post(
    "/documents/ingest",
    summary="Ingest documents (n8n / internal)",
    dependencies=[Depends(get_api_key)],  # X-API-Key required
)
async def ingest_documents(payload: dict):
    """
    Nhận văn bản từ n8n webhook và index vào ChromaDB.
    Protected by X-API-Key header.
    """
    from server.services.{domain}_ingest import ingest_{domain}_item
    
    try:
        result = await ingest_{domain}_item(payload)
        return result
    except Exception as e:
        logger.error(f"[/documents/ingest] Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
```

---

## 2. Admin Router Pattern

```python
# server/routers/admin/{domain}_admin_router.py
from fastapi import APIRouter, Depends
from server.core.security import require_admin
from server.models.users import User

router = APIRouter(prefix="/admin/{domain}", tags=["Admin - {Domain}"])

@router.get("/stats", summary="Get {domain} statistics")
async def get_stats(current_admin: User = Depends(require_admin)):
    """Chỉ admin mới truy cập được."""
    ...

@router.delete("/{item_id}", summary="Delete {domain} item")
async def delete_item(item_id: str, current_admin: User = Depends(require_admin)):
    ...
```

---

## 3. Mount Router trong `main.py`

```python
# ✅ ĐÚNG — Thêm vào đúng vị trí trong main.py
from server.routers.bav_{domain}_router import router as {domain}_router

# Mount với prefix /api/v1
app.include_router({domain}_router, prefix=settings.API_V1_STR)
```

---

## 4. SSE Event Types — Chuẩn giao tiếp Frontend

| Event Type | Khi nào | Payload |
|---|---|---|
| `token` | LLM đang sinh text | `{type, content: string}` |
| `tool_start` | Agent gọi tool | `{type, tool: string, args: dict}` |
| `tool_end` | Tool hoàn thành | `{type, tool: string, output_preview: string}` |
| `sources` | Sau khi tổng hợp | `{type, sources: list[dict]}` |
| `done` | Stream kết thúc | `{type, tool_calls: list[dict]}` |
| `error` | Có lỗi | `{type, message: string}` |

---

## 5. Response Models

```python
# ✅ ĐÚNG — Dùng Pydantic models cho type safety
from pydantic import BaseModel, Field
from typing import Optional, List

class Source(BaseModel):
    title: str
    type: str = "document"
    url: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    sources: List[Source] = Field(default_factory=list)
    tool_calls: List[dict] = Field(default_factory=list)
    agent_used: Optional[str] = None

class IngestResponse(BaseModel):
    status: str  # "success" | "error"
    chunks_indexed: int = 0
    source: str
    message: Optional[str] = None

# ❌ SAI — Return dict trực tiếp mà không validate
@router.post("/chat")
async def chat(req: dict):    # Không validate input
    result = agent(req["q"]) # KeyError nếu thiếu field
    return result             # Không biết structure output
```

---

## 6. Error Handling trong Router

```python
# ✅ ĐÚNG — HTTPException với status code và message rõ ràng
from fastapi import HTTPException, status

# 400 — Bad Request (input invalid)
raise HTTPException(
    status_code=status.HTTP_400_BAD_REQUEST,
    detail="query không được để trống"
)

# 401 — Unauthorized
raise HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Yêu cầu đăng nhập",
    headers={"WWW-Authenticate": "Bearer"},
)

# 403 — Forbidden
raise HTTPException(
    status_code=status.HTTP_403_FORBIDDEN,
    detail="Không có quyền truy cập"
)

# 404 — Not Found
raise HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail=f"Không tìm thấy item với id={item_id}"
)

# 500 — Server Error (luôn log trước khi raise)
logger.error(f"[endpoint] Unexpected error: {e}", exc_info=True)
raise HTTPException(
    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    detail="Lỗi hệ thống, vui lòng thử lại sau"
)
```

---

## 7. Security Guards — Khi nào dùng gì

| Endpoint | Guard | Lý do |
|---|---|---|
| `/chat`, `/chat/stream` | Không (public) | Sinh viên dùng |
| `/chat` (authenticated) | `Depends(get_current_user)` | Cần lưu history |
| `/documents/ingest` | `Depends(get_api_key)` | n8n automation |
| `/admin/*` | `Depends(require_admin)` | Chỉ admin |
| `/pipeline/*` | `Depends(get_api_key)` | Internal tooling |
