# Skill 08 — Error Handling & Logging

> Logging nhất quán giúp debug production issues nhanh hơn.
> Error handling đúng đắn tránh silent failures trong RAG pipeline.

---

## 1. Logger Setup — Luôn dùng `setup_logger()`

```python
# ✅ ĐÚNG — Dùng factory function từ logging_config
from server.core.logging_config import setup_logger

# Prefix chuẩn theo layer:
logger = setup_logger("agent.regulation")      # Agents
logger = setup_logger("service.job_indexer")   # Services
logger = setup_logger("router.scholarship")    # Routers
logger = setup_logger("core.security")         # Core modules

# ❌ SAI — Dùng logging module trực tiếp
import logging
logger = logging.getLogger(__name__)  # Không tuân theo format của project
```

---

## 2. Log Levels — Khi nào dùng gì

```python
# DEBUG — Chi tiết kỹ thuật (chỉ xem khi cần debug cụ thể)
logger.debug(f"[chunk_text] {len(text)} chars → {len(chunks)} chunks (size={chunk_size})")
logger.debug(f"BM25 scores: {bm25_scores[:5]}")

# INFO — Luồng xử lý bình thường (luôn log các bước quan trọng)
logger.info(f"[search_regulation] Query: '{query[:80]}', n={n_results}")
logger.info(f"[embed_and_upsert] {collection_name}: upserted {total} chunks")
logger.info(f"[Router] '{query[:50]}' → agent={result.get('agent')} confidence={result.get('confidence')}")

# WARNING — Tình huống bất thường nhưng không crash
logger.warning(f"[semantic_search] {collection_name} empty — no documents indexed yet")
logger.warning(f"[adv_rag] rank_bm25 not installed, falling back to semantic only")
logger.warning(f"[Regulation Critic] REJECTED: {audit_resp.content}")

# ERROR — Lỗi thực sự, cần attention (luôn kèm exception info)
logger.error(f"[adv_rag] ChromaDB error: {e}")
logger.error(f"[chat/stream] Unexpected error: {e}", exc_info=True)  # exc_info=True để log traceback

# CRITICAL — Lỗi nghiêm trọng (hệ thống không thể tiếp tục)
logger.critical(f"[startup] Database unreachable: {e}")
```

---

## 3. Log Message Format Chuẩn

```python
# Format: [ComponentName] Mô tả | key=value pairs
logger.info(f"[Router] '{query[:50]}' → agent={agent} confidence={conf:.2f}")
logger.info(f"[adv_rag] {collection} | pool={pool} → final={n} ({chars} chars)")
logger.error(f"[job_indexer] Failed to index JD: url={url} error={e}")

# ✅ ĐÚNG — Truncate query để tránh log quá dài
logger.info(f"[search] Query: '{query[:80]}'")     # Max 80 chars

# ❌ SAI — Log toàn bộ content dài
logger.info(f"[search] Query: '{query}'")           # Có thể hàng nghìn chars!
logger.info(f"[ingest] Content: '{full_text}'")     # Đừng log raw content!
```

---

## 4. Exception Handling Patterns

### Pattern 1: Graceful Fallback (cho agent/tool)
```python
# Khi lỗi → fallback giá trị mặc định, KHÔNG crash toàn hệ thống
async def route_query(query: str, ...) -> dict:
    try:
        resp = await llm.ainvoke([...])
        result = json.loads(resp.content)
        logger.info(f"[Router] Success: agent={result.get('agent')}")
        return result
    
    except json.JSONDecodeError as e:
        logger.warning(f"[Router] JSON parse failed: {e} — defaulting to regulation")
        return {"agent": "regulation", "confidence": 0.5, "refined_query": query, "reason": "Fallback"}
    
    except Exception as e:
        logger.error(f"[Router] Unexpected error: {e}", exc_info=True)
        return {"agent": "regulation", "confidence": 0.3, "refined_query": query, "reason": "Error fallback"}
```

### Pattern 2: Raise HTTPException (cho router)
```python
# Khi lỗi → raise HTTPException với thông tin đủ để client handle
@router.post("/chat")
async def chat_endpoint(request: ChatRequest):
    try:
        result = await chat_with_regulation_agent(request.query, request.chat_history)
        return result
    
    except ValueError as e:
        logger.warning(f"[/chat] Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    
    except Exception as e:
        logger.error(f"[/chat] Unexpected error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Lỗi hệ thống, vui lòng thử lại")
```

### Pattern 3: Return Error Dict (cho service/ingest)
```python
# Khi lỗi → return dict với status="error" (không crash caller)
async def ingest_from_url(url: str) -> dict:
    try:
        # ... processing
        return {"status": "success", "chunks": n, "source": url}
    
    except requests.RequestException as e:
        logger.error(f"[ingest] Network error: {url} — {e}")
        return {"status": "error", "error": f"Không thể fetch URL: {e}", "source": url}
    
    except Exception as e:
        logger.error(f"[ingest] Unexpected: {url} — {e}", exc_info=True)
        return {"status": "error", "error": str(e), "source": url}
```

### Pattern 4: SSE Error Event (cho streaming)
```python
# Trong SSE generator — yield error event thay vì raise
async def event_generator():
    try:
        async for event in stream_agent(query, history):
            yield f"data: {json.dumps(event)}\n\n"
    
    except Exception as e:
        logger.error(f"[stream] Error mid-stream: {e}", exc_info=True)
        # Yield error event để frontend biết
        error_ev = {"type": "error", "message": "Lỗi xử lý, vui lòng thử lại"}
        yield f"data: {json.dumps(error_ev)}\n\n"
    
    finally:
        # LUÔN yield done event để frontend kết thúc đúng
        yield f"data: {json.dumps({'type': 'done', 'tool_calls': []})}\n\n"
```

---

## 5. ChromaDB Error Handling

```python
# ✅ ĐÚNG — Xử lý gracefully khi ChromaDB không khả dụng
def semantic_search(collection_name: str, query: str, ...) -> list[dict]:
    try:
        client = get_chroma_client()
        col = client.get_collection(collection_name)
        count = col.count()
        
        if count == 0:
            logger.warning(f"[semantic_search] {collection_name} empty")
            return []
        
        results = col.query(...)
        return format_results(results)
    
    except Exception as e:
        logger.error(f"[semantic_search] Error in {collection_name}: {e}")
        return []  # Return empty list, NOT raise — agent sẽ handle
```

---

## 6. Validation với Pydantic

```python
from pydantic import BaseModel, validator, Field

class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    chat_history: list[dict] = Field(default_factory=list, max_items=20)
    major_code: str | None = Field(None, pattern=r"^[A-Z]{2,6}\d{2}$")
    
    @validator("query")
    def query_not_empty(cls, v):
        if not v.strip():
            raise ValueError("Query không được để trống hoặc chỉ có khoảng trắng")
        return v.strip()

# FastAPI tự động validate và trả về 422 Unprocessable Entity nếu fail
```

---

## 7. Logging Best Practices

```python
# ✅ ĐÚNG — Sử dụng f-string với lazy evaluation
logger.info(f"[search] Found {len(results)} docs in '{collection}'")

# ✅ ĐÚNG — Kèm context quan trọng
logger.error(f"[ingest] Failed: url={url}, status={response.status_code}, body={response.text[:200]}")

# ❌ SAI — Không kèm context
logger.error("Ingest failed")  # Không biết URL nào, lỗi gì

# ❌ SAI — Log sensitive data
logger.info(f"User login: email={email}, password={password}")  # Security risk!
logger.info(f"API key used: {api_key}")  # Security risk!

# ✅ ĐÚNG — Mask sensitive data
logger.info(f"User login: email={email}")  # Không log password
logger.info(f"API key: ...{api_key[-4:]}")  # Chỉ log 4 ký tự cuối
```

---

## 8. Startup & Shutdown Logging

```python
# Trong main.py @app.on_event("startup"):
system_logger.info("=== HVNH Multi-Agent System khởi động ===")
system_logger.info(f"Environment: {'PRODUCTION' if IS_PRODUCTION else 'DEVELOPMENT'}")
system_logger.info(f"API docs: http://localhost:8000{settings.API_V1_STR}/docs")
system_logger.info(f"Agents active: regulation, job, research, it-study, scholarship")
```
