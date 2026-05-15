# Skill 03 — Agent Development Pattern

> Mọi agent mới trong hệ thống HVNH **PHẢI** tuân theo pattern LangGraph StateGraph này.
> Copy template, thay thế domain-specific content, KHÔNG phát minh lại wheel.

---

## 1. Cấu trúc Agent Chuẩn (Template)

### File: `server/agents/bav_{domain}_agent.py`

```python
"""
BAV {Domain} Agent — {Mô tả ngắn gọn chức năng}

Thiết kế:
  - INPUT: {mô tả input}
  - OUTPUT: {mô tả output}
  - Collection: {tên collection ChromaDB}
  - Pattern: LangGraph StateGraph (orchestrator → tools → critic → extract_sources)
"""
from typing import TypedDict, Annotated, Sequence, Literal

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt.tool_node import ToolNode

from server.core.config import settings
from server.core.logging_config import setup_logger
from server.services.embedding_engine import advanced_rag_search

logger = setup_logger("agent.{domain}")  # Thay {domain}

# Collection từ Settings — KHÔNG hardcode
DOMAIN_COLLECTION = settings.COLLECTION_{DOMAIN}  # Thay bằng key phù hợp


# =====================================================
# TOOLS — Các @tool function agent có thể gọi
# =====================================================
@tool
def search_{domain}(query: str, n_results: int = 5) -> str:
    """Mô tả tool rõ ràng, ngắn gọn — LLM dùng để decide khi nào gọi tool này.
    
    Sử dụng khi:
    - [liệt kê use case 1]
    - [liệt kê use case 2]
    
    Args:
        query: Câu hỏi của sinh viên
        n_results: Số kết quả trả về (mặc định 5)
    
    Returns:
        Nội dung các tài liệu liên quan được format sẵn.
    """
    logger.info(f"[search_{domain}] Query: '{query[:80]}', n={n_results}")
    
    results = advanced_rag_search(
        collection_name=DOMAIN_COLLECTION,
        query=query,
        n_results=n_results,
        candidate_pool=min(n_results * 4, 30),  # BM25 pool = 4x final results
        max_chars=3500,
    )
    
    if not results:
        return "⚠️ Chưa tìm thấy thông tin phù hợp. Vui lòng thử lại với từ khóa khác."
    
    formatted = []
    for i, r in enumerate(results, 1):
        meta = r.get("metadata", {})
        source_url = meta.get("source", "")
        title = meta.get("title", "Tài liệu HVNH")
        
        content = r["document"]
        if source_url.startswith("http"):
            content += f"\n\nSource URL: {source_url}"
        
        formatted.append(f"📋 **[{i}] {title}**\n{content[:1200]}")
    
    return "\n\n---\n\n".join(formatted)


# Thêm tools từ tools/ directory nếu cần
# from server.agents.tools.{domain}_tools import some_tool


# =====================================================
# SYSTEM PROMPT
# =====================================================
SYSTEM_PROMPT = """Bạn là trợ lý {mô tả vai trò} của Học viện Ngân hàng (HVNH).

**Vai trò & Quy tắc hoạt động:**
- Bạn đang ở mốc thời gian: năm 2026.
- [Mô tả nhiệm vụ chính của agent]
- [Quy tắc đặc thù của domain]

**Khả năng Tools:**
- `search_{domain}`: [Mô tả khi dùng tool này]

**Quy tắc trả lời:**
1. Trả lời bằng tiếng Việt, thân thiện, format Markdown rõ ràng.
2. LUÔN trích dẫn nguồn ở cuối câu trả lời (### 📍 Tham khảo).
3. Dựa chính xác vào dữ liệu RAG, TUYỆT ĐỐI không bịa đặt số liệu.
4. Nếu dữ liệu cũ hơn 2 năm, thêm cảnh báo: ⚠️ Thông tin có thể đã thay đổi.
"""

CRITIC_PROMPT = """Bạn là Compliance Auditor kiểm định kết quả RAG.

**Tiêu chí kiểm định:**
1. **Tính Cập Nhật**: Dữ liệu RAG có phù hợp mốc thời gian không?
2. **Sự phù hợp**: Kết quả có trực tiếp trả lời câu hỏi sinh viên không?
3. **Tính chính xác**: Có số liệu, điều kiện quan trọng nào bị thiếu không?

Nếu đạt: "APPROVED"
Nếu không đạt: "REJECT: [Lý do cụ thể]"
"""


# =====================================================
# LANGGRAPH STATE
# =====================================================
class {Domain}State(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    sources: list[dict]
    iteration: int
    is_valid: bool


# =====================================================
# TOOLS LIST
# =====================================================
TOOLS = [search_{domain}]


# =====================================================
# NODES
# =====================================================
async def orchestrator_node(state: {Domain}State, config: RunnableConfig) -> dict:
    """Node Orchestrator: Lập kế hoạch và tổng hợp câu trả lời."""
    logger.info(f"[{Domain} Agent] Orchestrating... iteration {state.get('iteration', 0)}")
    
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.1,
        max_tokens=1500,
        api_key=settings.OPENAI_API_KEY
    ).bind_tools(TOOLS)
    
    system_msg = SystemMessage(content=SYSTEM_PROMPT)
    messages = list(state["messages"])
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages.insert(0, system_msg)
    
    response = await llm.ainvoke(messages, config)
    return {"messages": [response], "iteration": state.get("iteration", 0) + 1}


async def critic_node(state: {Domain}State) -> dict:
    """Node Critic: Kiểm tra tính chính xác của RAG."""
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=settings.OPENAI_API_KEY)
    
    tool_msgs = [m for m in state["messages"] if isinstance(m, ToolMessage)]
    if not tool_msgs:
        return {"is_valid": True}
    
    audit_prompt = f"{CRITIC_PROMPT}\n\nNội dung RAG:\n{tool_msgs[-1].content}"
    audit_resp = await llm.ainvoke([HumanMessage(content=audit_prompt)])
    
    is_valid = "APPROVED" in audit_resp.content.upper()
    if not is_valid:
        logger.warning(f"[{Domain} Critic] REJECTED: {audit_resp.content}")
        feedback = AIMessage(
            content=f"⚠️ Compliance Critic: {audit_resp.content}. Hãy tìm lại với từ khóa chi tiết hơn."
        )
        return {"is_valid": False, "messages": [feedback]}
    
    return {"is_valid": True}


def extract_sources(state: {Domain}State) -> dict:
    """Extract source metadata từ ToolMessages."""
    sources = []
    for msg in state["messages"]:
        if isinstance(msg, ToolMessage) and "📋" in msg.content:
            lines = msg.content.split("\n")
            for line in lines:
                if line.startswith("📋"):
                    sources.append({"title": line.replace("📋", "").strip(), "type": "{domain}"})
    return {"sources": sources}


# =====================================================
# ROUTING FUNCTIONS
# =====================================================
def router(state: {Domain}State) -> Literal["tools", "extract_sources"]:
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return "extract_sources"


def critic_router(state: {Domain}State) -> Literal["agent", "extract_sources"]:
    if not state.get("is_valid", True) and state.get("iteration", 0) < 3:
        return "agent"
    return "extract_sources"


# =====================================================
# GRAPH FACTORY
# =====================================================
def create_{domain}_graph():
    workflow = StateGraph({Domain}State)
    
    workflow.add_node("agent", orchestrator_node)
    workflow.add_node("tools", ToolNode(TOOLS))
    workflow.add_node("critic", critic_node)
    workflow.add_node("extract_sources", extract_sources)
    
    workflow.set_entry_point("agent")
    
    workflow.add_conditional_edges("agent", router, {
        "tools": "tools",
        "extract_sources": "extract_sources",
    })
    workflow.add_edge("tools", "critic")
    workflow.add_conditional_edges("critic", critic_router, {
        "agent": "agent",
        "extract_sources": "extract_sources",
    })
    workflow.add_edge("extract_sources", END)
    
    graph = workflow.compile()
    logger.info(f"[Graph] {Domain} Agent Graph đã sẵn sàng")
    return graph


# Singleton pattern — chỉ tạo graph 1 lần
_{domain}_graph = None

def get_{domain}_graph():
    global _{domain}_graph
    if _{domain}_graph is None:
        _{domain}_graph = create_{domain}_graph()
    return _{domain}_graph


# =====================================================
# PUBLIC API — Gọi từ Router
# =====================================================
async def chat_with_{domain}_agent(query: str, chat_history: list[dict] = None) -> dict:
    """
    Main entry point cho Router gọi agent.
    
    Returns:
        {
            "response": str,       # Câu trả lời cuối cùng
            "sources": list[dict], # Danh sách nguồn trích dẫn
            "tool_calls": list[dict] # Log các tool đã gọi
        }
    """
    messages = []
    if chat_history:
        for msg in chat_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
    messages.append(HumanMessage(content=query))
    
    initial_state: {Domain}State = {
        "messages": messages,
        "sources": [],
        "iteration": 0,
        "is_valid": True,
    }
    
    graph = get_{domain}_graph()
    result = await graph.ainvoke(initial_state)
    
    response_text = ""
    for msg in reversed(result["messages"]):
        if isinstance(msg, AIMessage) and not msg.tool_calls:
            response_text = msg.content
            break
    
    tool_calls_log = []
    for msg in result["messages"]:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            for tc in msg.tool_calls:
                tool_calls_log.append({"tool": tc["name"], "args": tc["args"]})
    
    return {
        "response": response_text,
        "sources": result.get("sources", []),
        "tool_calls": tool_calls_log,
    }


async def stream_{domain}_agent(query: str, chat_history: list[dict] = None):
    """
    SSE Streaming version — dùng cho router endpoint /chat/stream.
    Yield các event: token | tool_start | tool_end | sources | done
    """
    logger.info(f"[Stream] Nhận câu hỏi: '{query[:100]}'")
    
    messages = []
    if chat_history:
        for msg in chat_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
    messages.append(HumanMessage(content=query))
    
    initial_state: {Domain}State = {
        "messages": messages,
        "sources": [],
        "iteration": 0,
        "is_valid": True,
    }
    
    graph = get_{domain}_graph()
    tool_calls_log = []
    
    async for event in graph.astream_events(initial_state, version="v2"):
        kind = event["event"]
        
        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            if hasattr(chunk, "content") and chunk.content:
                yield {"type": "token", "content": chunk.content}
        
        elif kind == "on_tool_start":
            tool_name = event.get("name", "unknown")
            tool_input = event["data"].get("input", {})
            yield {
                "type": "tool_start",
                "tool": tool_name,
                "args": {k: str(v)[:100] for k, v in tool_input.items()} if isinstance(tool_input, dict) else {}
            }
            tool_calls_log.append({"tool": tool_name})
        
        elif kind == "on_tool_end":
            yield {"type": "tool_end", "tool": event.get("name", "unknown")}
    
    # Lấy sources từ final state (invoke lần 2 để extract)
    try:
        result = await graph.ainvoke(initial_state)
        sources = result.get("sources", [])
        if sources:
            yield {"type": "sources", "sources": sources}
    except Exception:
        pass
    
    yield {"type": "done", "tool_calls": tool_calls_log}
    logger.info(f"[Stream] Hoàn tất | Tools: {len(tool_calls_log)}")
```

---

## 2. Checklist tạo Agent mới

Khi tạo agent mới, AI coding agent phải đảm bảo:

- [ ] File đặt tên đúng pattern: `bav_{domain}_agent.py`
- [ ] SYSTEM_PROMPT bằng tiếng Việt, có vai trò rõ ràng
- [ ] CRITIC_PROMPT để kiểm định RAG (luôn có ngay cả khi đơn giản)
- [ ] Collection dùng `settings.COLLECTION_*` — KHÔNG hardcode
- [ ] Logger: `setup_logger("agent.{domain}")`
- [ ] Singleton pattern với `get_{domain}_graph()`
- [ ] Cả 2 entrypoints: `chat_with_{domain}_agent()` và `stream_{domain}_agent()`
- [ ] Router `{domain}_router.py` được tạo và mount trong `main.py`
- [ ] Tool có docstring rõ ràng (LLM dùng docstring để decide khi nào gọi)

---

## 3. Router Agent — Thêm route mới

Khi thêm agent mới, **BẮT BUỘC** cập nhật `bav_router_agent.py`:

```python
# Trong ROUTER_SYSTEM_PROMPT — thêm vào danh sách agents:
"""
- **{domain}**: {Mô tả ngắn khi nào route đến agent này}
"""

# Trong JSON output format — thêm option:
"""
  "agent": "<job|regulation|major|research|{domain}|general>",
"""
```

---

## 4. Tool Functions — Best Practices

```python
# ✅ ĐÚNG — Tool có docstring đủ để LLM tự quyết định
@tool
def search_scholarship(query: str, gpa: float = None, drl: float = None) -> str:
    """Tìm kiếm thông tin học bổng HVNH. Sử dụng khi sinh viên hỏi về điều kiện,
    mức học bổng, cách nộp đơn. Nếu biết GPA và điểm rèn luyện, truyền vào để
    lọc kết quả phù hợp hơn.
    
    Args:
        query: Câu hỏi về học bổng
        gpa: GPA hệ 4 của sinh viên (optional)
        drl: Điểm rèn luyện của sinh viên (optional)
    """
    ...

# ❌ SAI — Docstring mơ hồ, LLM không biết khi nào gọi
@tool
def search(q: str) -> str:
    """Search."""
    ...
```

---

## 5. Iteration Limit — Chống vòng lặp vô hạn

```python
# ✅ ĐÚNG — Luôn có max_iterations trong critic_router
def critic_router(state) -> Literal["agent", "extract_sources"]:
    # Tối đa 3 lần lặp lại — sau đó buộc kết thúc
    if not state.get("is_valid", True) and state.get("iteration", 0) < 3:
        return "agent"
    return "extract_sources"  # Always terminate

# ❌ SAI — Không giới hạn, có thể vòng lặp vô hạn
def critic_router(state):
    if not state.get("is_valid", True):
        return "agent"   # Có thể loop forever!
```
