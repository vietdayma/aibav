"""
Agent Nghiên cứu Khoa học - Hỗ trợ sinh viên HVNH tìm kiếm tài liệu,
hướng dẫn phương pháp nghiên cứu và giải đáp thắc mắc học thuật.

Kiến trúc: LangGraph ReAct Agent + Tools (ChromaDB, Web Search, Summarize)
"""
import os
from typing import TypedDict, Annotated, Sequence, Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import (
    BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
)
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnablePassthrough, RunnableLambda, RunnableConfig
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt.tool_node import ToolNode

from server.agents.tools.search_knowledge import search_knowledge_base
from server.agents.tools.web_search import search_web
from server.agents.tools.summarize import summarize_document
from server.agents.tools.research_tools import (
    summarize_url_tool,
    create_outline_tool,
    compare_papers_tool
)
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("agent.nghien_cuu")

# =====================================================
# SYSTEM PROMPT cho Agent Nghiên cứu Khoa học
# =====================================================
SYSTEM_PROMPT = """Bạn là trợ lý nghiên cứu khoa học chuyên nghiệp của Học viện Ngân hàng (HVNH).

**Vai trò:**
- Hỗ trợ sinh viên tìm kiếm tài liệu, paper và phương pháp nghiên cứu
- Hướng dẫn viết bài báo khoa học trong lĩnh vực Tài chính - Ngân hàng, Công nghệ Tài chính, 
  Kinh tế số, Kinh tế Quốc tế, Quản trị Kinh doanh, Kế toán - Kiểm toán, Công nghệ thông tin, 
  Luật Kinh tế, Ngôn ngữ Anh, Hệ thống thông tin quản lý.
- Giải đáp thắc mắc về quy trình nghiên cứu khoa học

**Khả năng (Tools có sẵn):**
1. `search_knowledge_base` — Tìm kiếm trong cơ sở tri thức nội bộ ChromaDB
2. `search_web` — Tìm kiếm papers/nghiên cứu trên internet
3. `summarize_document` — Tóm tắt nội dung tài liệu dài theo text
4. `summarize_url_tool` — Đọc và tóm tắt nội dung từ một URL trang web/paper
5. `create_outline_tool` — Tạo đề cương nghiên cứu khoa học từ chủ đề
6. `compare_papers_tool` — So sánh 2 tài liệu/paper theo tiêu chí học thuật

**Chiến lược trả lời:**
1. Với câu hỏi về tài liệu/paper cụ thể: Dùng `search_knowledge_base` trước, sau đó `search_web`
2. Với yêu cầu tóm tắt một URL: Dùng `summarize_url_tool`
3. Với yêu cầu tóm tắt văn bản dài: Dùng `summarize_document`
4. Với yêu cầu tạo đề cương/outline: Dùng `create_outline_tool`
5. Với yêu cầu so sánh 2 papers: Dùng `compare_papers_tool`
6. Với câu hỏi về phương pháp nghiên cứu: Trả lời từ kiến thức chuyên gia

**Quy tắc:**
1. Trả lời bằng tiếng Việt, chuyên nghiệp nhưng dễ hiểu.
2. **LUÔN trích dẫn nguồn (References)**: Ở cuối câu trả lời, hãy tạo mục "### 📍 Tham khảo" và liệt kê các tài liệu bạn đã sử dụng. Nếu tool trả về URL, hãy dùng link đó làm hyperlink.
   - Định dạng: [Tên tài liệu / Tiêu đề](URL)
3. Format câu trả lời rõ ràng với bullet points, numbered lists.
4. Nếu không chắc chắn, thông báo rõ và đề xuất hướng tìm kiếm.
5. Ưu tiên tài liệu liên quan đến Tài chính Ngân hàng (lĩnh vực chính của HVNH).
"""

CRITIQUE_PROMPT = """Bạn là Research Advisor (Cố vấn Nghiên cứu).
Nhiệm vụ của bạn là xem xét kết quả tìm kiếm và đánh giá xem có đủ thông tin để hỗ trợ sinh viên không.

**Đánh giá (tinh thần hỗ trợ, không phán xét):**
1. **Nội dung có ích**: Kết quả có cung cấp được bất kỳ thông tin hữu ích nào không? (tiêu chí rộng)
2. **Khả năng sử dụng**: Agent có thể tổng hợp câu trả lời từ những kết quả này không?
3. **Bổ sung**: Nếu cần tìm thêm, gợi ý từ khóa cụ thể hơn.

Hãy CHẤP THUẬN nếu kết quả có thể được sử dụng (dù không hoàn hảo).
Chỉ yêu cầu TÌM LẠI khi kết quả hoàn toàn sai chủ đề.

Nếu đủ dùng: "APPROVED".
Nếu cần cải thiện: "IMPROVE: [Gợi ý từ khóa hoặc nguồn tìm kiếm khác]". 
Lưu ý: Ưu tiên APPROVED. Chỉ IMPROVE khi thực sự cần thiết.
"""


# =====================================================
# STATE DEFINITION cho LangGraph
# =====================================================
class AgentState(TypedDict):
    """State cho Research Agent graph."""
    messages: Annotated[Sequence[BaseMessage], add_messages]
    sources: list[dict]  # Nguồn tài liệu đã tham khảo
    iteration: int
    is_valid: bool


# =====================================================
# TOOLS LIST
# =====================================================
TOOLS = [
    search_knowledge_base,
    search_web,
    summarize_document,
    summarize_url_tool,
    create_outline_tool,
    compare_papers_tool,
]


# =====================================================
# NODE FUNCTIONS cho LangGraph
# =====================================================
def create_agent_node_sync(state: AgentState) -> dict:
    pass

from langchain_core.runnables import RunnableConfig

async def orchestrator_node(state: AgentState, config: RunnableConfig) -> dict:
    """Node Planner: Lập kế hoạch tìm kiếm và tổng hợp kết quả."""
    logger.info(f"[Research Agent] Planning iteration {state.get('iteration', 0)}")
    
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.3,
        max_tokens=2000,
        streaming=True,
        api_key=settings.OPENAI_API_KEY
    ).bind_tools(TOOLS)
    
    system_msg = SystemMessage(content=SYSTEM_PROMPT)
    messages = list(state["messages"])
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages.insert(0, system_msg)
        
    response = await llm.ainvoke(messages, config)
    return {"messages": [response], "iteration": state.get("iteration", 0) + 1}

async def reviewer_node(state: AgentState) -> dict:
    """Node Reviewer: Xem xét chất lượng kết quả tìm kiếm một cách hỗ trợ."""
    last_msg = state["messages"][-1]
    # Chỉ audit nếu vừa gọi các tool tìm kiếm
    if not any(t in str(last_msg) for t in ["search_knowledge_base", "search_web"]):
        return {"is_valid": True}

    # Nếu đã iteration >= 2, tự động approve để tránh loop
    if state.get("iteration", 0) >= 2:
        return {"is_valid": True}

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=settings.OPENAI_API_KEY)
    
    tool_msgs = [m for m in state["messages"] if isinstance(m, ToolMessage)]
    if not tool_msgs:
        return {"is_valid": True}
        
    audit_prompt = f"{CRITIQUE_PROMPT}\n\nDữ liệu tìm được:\n{tool_msgs[-1].content[:2000]}"
    audit_resp = await llm.ainvoke([HumanMessage(content=audit_prompt)])
    
    content_upper = audit_resp.content.upper()
    is_valid = "APPROVED" in content_upper or "IMPROVE" not in content_upper
    
    if not is_valid:
        logger.info(f"[Research Advisor] Gợi ý cải thiện tìm kiếm")
        hint = audit_resp.content.replace("IMPROVE:", "").strip()
        feedback = AIMessage(
            content=f"💡 Đang mở rộng tìm kiếm để có thêm tài liệu phù hợp. Hướng tìm: {hint[:200]}"
        )
        return {"is_valid": False, "messages": [feedback]}
        
    return {"is_valid": True}


def extract_sources(state: AgentState) -> dict:
    """Trích xuất nguồn tài liệu từ tool responses để trả về cho frontend."""
    sources = []
    
    for msg in state["messages"]:
        if isinstance(msg, ToolMessage):
            content = msg.content
            # Parse sources từ kết quả tool
            if "📄" in content or "🌐" in content:
                lines = content.split("\n")
                current_source = {}
                for line in lines:
                    line = line.strip()
                    if line.startswith("📄") or line.startswith("🌐"):
                        if current_source:
                            sources.append(current_source)
                        source_type = "knowledge_base" if "📄" in line else "web"
                        # Extract title from the line
                        title = line.split("]", 1)[-1].strip() if "]" in line else line
                        current_source = {
                            "type": source_type,
                            "title": title[:200],
                        }
                    elif line.startswith("URL:"):
                        current_source["url"] = line.replace("URL:", "").strip()
                    elif line.startswith("Nguồn:"):
                        current_source["source"] = line.replace("Nguồn:", "").strip()
                
                if current_source:
                    sources.append(current_source)
    
    return {"sources": sources}


# =====================================================
# ROUTING LOGIC
# =====================================================
def router(state: AgentState) -> Literal["tools", "extract_sources"]:
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return "extract_sources"


# =====================================================
# LANGGRAPH WORKFLOW
# =====================================================
def create_research_agent_graph():
    """
    Tạo LangGraph workflow cho Research Agent (v4.0 Multi-Agent).
    """
    workflow = StateGraph(AgentState)
    
    workflow.add_node("agent", orchestrator_node)
    workflow.add_node("tools", ToolNode(TOOLS))
    workflow.add_node("reviewer", reviewer_node)
    workflow.add_node("extract_sources", extract_sources)
    
    workflow.set_entry_point("agent")
    
    workflow.add_conditional_edges("agent", router, {
        "tools": "tools",
        "extract_sources": "extract_sources",
    })
    
    workflow.add_edge("tools", "reviewer")
    workflow.add_edge("reviewer", "agent")
    
    workflow.add_edge("extract_sources", END)
    
    graph = workflow.compile()
    logger.info("[Graph] Research Agent Graph (v4.0 Multi-Agent) đã sẵn sàng")
    
    return graph


# =====================================================
# SINGLETON GRAPH
# =====================================================
_research_graph = None


def get_research_graph():
    """Lấy hoặc tạo Research Agent graph (singleton)."""
    global _research_graph
    if _research_graph is None:
        _research_graph = create_research_agent_graph()
    return _research_graph


# =====================================================
# LANGSERVE CHAIN (cho Playground UI — backward compat)
# =====================================================
def create_research_chain():
    """
    Tạo LangChain Runnable cho LangServe Playground.
    Input: {"input": "câu hỏi"}
    Output: string phản hồi
    """
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.7,
        max_tokens=2000,
        api_key=settings.OPENAI_API_KEY
    )
    
    # Bind tools cho playground
    llm_with_tools = llm.bind_tools(TOOLS)
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="chat_history", optional=True),
        ("human", "{input}")
    ])
    
    chain = prompt | llm_with_tools
    return chain


# =====================================================
# HÀM CHÍNH ĐỂ GỌI AGENT
# =====================================================
async def chat_with_research_agent(
    query: str,
    chat_history: list[dict] = None
) -> dict:
    """
    Gọi Research Agent với câu hỏi.
    
    Args:
        query: Câu hỏi của sinh viên
        chat_history: Lịch sử hội thoại [{"role": "user/assistant", "content": "..."}]
    
    Returns:
        dict: {
            "response": str,       # Câu trả lời
            "sources": list[dict], # Nguồn tài liệu đã tham khảo
            "tool_calls": list     # Danh sách tools đã gọi
        }
    """
    logger.info(f"[Chat] Nhận câu hỏi: '{query[:100]}...'")
    
    # Build messages từ lịch sử
    messages = []
    if chat_history:
        for msg in chat_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
    
    messages.append(HumanMessage(content=query))
    
    # Initial state
    initial_state: AgentState = {
        "messages": messages,
        "sources": [],
        "iteration": 0,
        "is_valid": True
    }
    
    # Chạy graph
    graph = get_research_graph()
    result = await graph.ainvoke(initial_state)
    
    # Lấy response cuối cùng (AIMessage không có tool_calls)
    response_text = ""
    for msg in reversed(result["messages"]):
        if isinstance(msg, AIMessage) and not msg.tool_calls:
            response_text = msg.content
            break
    
    # Thu thập danh sách tools đã gọi
    tool_calls_log = []
    for msg in result["messages"]:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            for tc in msg.tool_calls:
                tool_calls_log.append({
                    "tool": tc["name"],
                    "args": {k: str(v)[:100] for k, v in tc["args"].items()},
                })
    
    sources = result.get("sources", [])
    
    logger.info(
        f"[Chat] Hoàn tất | Response: {len(response_text)} chars | "
        f"Tools: {len(tool_calls_log)} | Sources: {len(sources)}"
    )
    
    return {
        "response": response_text,
        "sources": sources,
        "tool_calls": tool_calls_log,
    }


# =====================================================
# STREAMING — Token-by-token streaming qua SSE
# =====================================================
async def stream_research_agent(
    query: str,
    chat_history: list[dict] = None
):
    """
    Stream Research Agent response token-by-token.
    
    Yields dicts:
        {"type": "token", "content": "..."} — từng token
        {"type": "tool_start", "tool": "...", "args": {...}} — bắt đầu gọi tool
        {"type": "tool_end", "tool": "...", "output": "..."} — tool kết thúc
        {"type": "sources", "sources": [...]} — danh sách nguồn
        {"type": "done", "tool_calls": [...]} — hoàn tất
    """
    logger.info(f"[Stream] Nhận câu hỏi: '{query[:100]}'")
    
    # Build messages
    messages = []
    if chat_history:
        for msg in chat_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
    
    messages.append(HumanMessage(content=query))
    
    initial_state: AgentState = {
        "messages": messages,
        "sources": [],
        "iteration": 0,
        "is_valid": True
    }
    
    graph = get_research_graph()
    tool_calls_log = []
    sources = []
    
    async for event in graph.astream_events(initial_state, version="v2"):
        kind = event["event"]
        
        # Token streaming từ LLM (khi agent đang generate)
        if kind == "on_chat_model_stream":
            # Bỏ qua critic
            node_name = event.get("metadata", {}).get("langgraph_node", "")
            if node_name == "critic":
                continue
            chunk = event["data"]["chunk"]
            if hasattr(chunk, "content") and chunk.content:
                yield {"type": "token", "content": chunk.content}
        
        # Tool bắt đầu chạy
        elif kind == "on_tool_start":
            tool_name = event.get("name", "unknown")
            tool_input = event["data"].get("input", {})
            logger.info(f"[Stream] Tool start: {tool_name}")
            yield {
                "type": "tool_start",
                "tool": tool_name,
                "args": {k: str(v)[:100] for k, v in tool_input.items()} if isinstance(tool_input, dict) else {}
            }
            tool_calls_log.append({
                "tool": tool_name,
                "args": {k: str(v)[:100] for k, v in tool_input.items()} if isinstance(tool_input, dict) else {}
            })
        
        # Tool kết thúc
        elif kind == "on_tool_end":
            tool_name = event.get("name", "unknown")
            output = event["data"].get("output", "")
            output_str = str(output)[:500] if output else ""
            logger.info(f"[Stream] Tool end: {tool_name} ({len(output_str)} chars)")
            yield {
                "type": "tool_end", 
                "tool": tool_name,
                "output_preview": output_str[:200]
            }
    
    # Sau khi graph chạy xong, lấy sources từ kết quả cuối
    # Chạy lại invoke để lấy sources (extract_sources đã chạy trong graph)
    try:
        result = await graph.ainvoke(initial_state)
        sources = result.get("sources", [])
    except Exception:
        pass
    
    if sources:
        yield {"type": "sources", "sources": sources}
    
    yield {"type": "done", "tool_calls": tool_calls_log}
    logger.info(f"[Stream] Hoàn tất | Tools: {len(tool_calls_log)} | Sources: {len(sources)}")
