"""
BAV Regulation Agent - Hỏi đáp Quy chế Học viện Ngân hàng (HVNH)
RAG Agent sử dụng ChromaDB collection riêng cho quy chế, chính sách HVNH.
"""
from typing import TypedDict, Annotated, Sequence, Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import (
    BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
)
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt.tool_node import ToolNode
from langchain_core.runnables import RunnableConfig

from server.core.config import settings
from server.core.logging_config import setup_logger
from server.services.embedding_engine import (
    advanced_rag_search, format_rag_context
)

logger = setup_logger("agent.quy_che")

# Collection ChromaDB cho quy chế HVNH
REGULATION_COLLECTION = settings.COLLECTION_REGULATIONS


# =====================================================
# TOOL: Tìm kiếm quy chế trong ChromaDB
# =====================================================
@tool
def search_regulation(query: str, n_results: int = 5) -> str:
    """Tìm kiếm quy định, quy chế, chính sách của Học viện Ngân hàng trong cơ sở dữ liệu.
    
    Sử dụng khi:
    - User hỏi về quy chế học tập, thi cử, điểm số
    - Hỏi về chính sách học bổng, miễn giảm học phí
    - Hỏi về quy định kỷ luật, khen thưởng
    - Hỏi về thủ tục hành chính, đăng ký môn học
    
    Args:
        query: Câu hỏi về quy chế/chính sách
        n_results: Số điều khoản trả về (mặc định 5)
    
    Returns:
        Nội dung các điều khoản quy chế liên quan.
    """
    logger.info(f"[search_regulation] Query: '{query[:80]}', n={n_results}")

    results = advanced_rag_search(
        collection_name=REGULATION_COLLECTION,
        query=query,
        n_results=n_results,
        candidate_pool=min(n_results * 4, 30),  # BM25 pool = 4x final results
        max_chars=3500,
    )

    if not results:
        return (
            f"⚠️ Chưa tìm thấy quy định phù hợp trong hệ thống. "
            "Vui lòng nạp dữ liệu quy chế HVNH trước."
        )

    formatted = []
    for i, r in enumerate(results, 1):
        meta = r.get("metadata", {})
        source_url = meta.get("source", "")
        title  = meta.get("title", "Tài liệu HVNH")
        page   = meta.get("page", "")

        header = f"📋 **[{i}] {title}**"
        if page:
            header += f" (Trang {page})"
        
        # Thêm URL vào content để LLM thấy
        content = r['document']
        if source_url.startswith("http"):
            content += f"\n\nSource URL: {source_url}"

        formatted.append(f"{header}\n{content[:1200]}")

    logger.info(f"[search_regulation] Đã tìm được {len(results)} điều khoản (BM25+semantic+RRF)")
    return "\n\n---\n\n".join(formatted)



# =====================================================
# SYSTEM PROMPT
# =====================================================
SYSTEM_PROMPT = """Bạn là trợ lý giải đáp quy chế, sự kiện, học bổng và thủ tục hành chính của Học viện Ngân hàng (HVNH).

**Vai trò & Quy tắc hoạt động:**
- Bạn đang ở mốc thời gian: ** năm 2026**.
- Giải đáp chính xác các câu hỏi về quy chế đào tạo, thi cử. (Sử dụng `search_regulation`)
- **ƯU TIÊN DỮ LIỆU MỚI**: Luôn ưu tiên thông tin từ các văn bản năm 2025, 2026. Nếu chỉ tìm thấy dữ liệu cũ (VD: 2023) mà sinh viên hỏi về năm hiện tại, hãy trả lời dựa trên dữ liệu đó nhưng **BẮT BUỘC** kèm theo cảnh báo: "⚠️ Lưu ý: Thông tin này dựa trên quy định năm 2023, bạn nên kiểm tra lại thông báo mới nhất từ Phòng Đào tạo."
- **Hành chính (Thủ tục):**
  - Nếu sinh viên xin **xuất bảng điểm / giấy xác nhận điểm**: Yêu cầu Mã sinh viên (nếu chưa có). Đã có thì gọi `export_transcript_tool`.
  - Nếu sinh viên xin **bảo lưu / thôi học**: Gợi ý viết 1 Email gửi Phòng Đào Tạo (daotao@hvnh.edu.vn) and soạn sẵn template Email cho sinh viên.
- **Học bổng:**
  - Nếu sinh viên hỏi "tôi có được học bổng không", BẮT BUỘC HỎI LẠI: "Điểm GPA (hệ 4) và Điểm rèn luyện của bạn là bao nhiêu?".
  - Khi đã có GPA và ĐRL, gọi `calculate_and_submit_scholarship_tool`.
- **Sự kiện:**
  - Nếu sinh viên hỏi sự kiện gì sắp diễn ra, dùng `search_bav_events_tool`.

**Khả năng Tools:**
- `search_regulation`: Tra cứu điều khoản quy chế (RAG).
- `calculate_and_submit_scholarship_tool`: Tính học bổng và mô phỏng nộp đơn.
- `search_bav_events_tool`: Tìm sự kiện hvnh.
- `export_transcript_tool`: Kéo/tải bảng điểm pdf.

**Quy tắc trả lời:**
1. Trả lời bằng tiếng Việt, thân thiện, format Markdown rõ ràng, in đậm thông tin quan trọng.
2. **LUÔN trích dẫn nguồn (References)**: Ở cuối câu trả lời, hãy tạo một mục mang tên "### 📍 Tham khảo" và liệt kê các link `Source URL` mà bạn đã sử dụng từ tool `search_regulation`. Nếu tool trả về nhiều nguồn, hãy liệt kê hết để tăng tính tin cậy. 
   - Ví dụ: [Tên tài liệu](Tên URL bài gốc)
3. Dựa chính xác vào nội dung RAG, TUYỆT ĐỐI không tự bịa đặt số liệu hoặc quy chế.
4. **KIỂM TRA TÍNH CẬP NHẬT**: Nếu dữ liệu RAG có mốc thời gian cũ hơn 2 năm so với hiện tại (2026), hãy nhắc nhở sinh viên về việc thông tin có thể đã thay đổi.
5. LUÔN chú ý hiểu theo nghĩa tương đương (Ví dụ: "chuẩn đầu ra ngoại ngữ" chính là "yêu cầu năng lực ngôn ngữ Anh / chuẩn Tiếng Anh"). Hãy linh hoạt tổng hợp nếu trong RAG có các thông tin đồng nghĩa.
"""

CRITIC_PROMPT = """Bạn là Quality Advisor (Cố vấn Chất lượng Thông tin).
Nhiệm vụ của bạn là xem xét kết quả RAG từ `search_regulation` và đánh giá xem có đủ để trả lời câu hỏi không.

**Tiêu chí đánh giá (linh hoạt):**
1. **Tính liên quan**: Kết quả có chứa thông tin liên quan đến câu hỏi không? (ngay cả một phần cũng chấp nhận)
2. **Nội dung thực chất**: Có ít nhất 1 điều khoản/thông tin cụ thể không?
3. **Có thể sử dụng**: Agent có thể dùng kết quả này để đưa ra câu trả lời hợp lý không?

Hãy CHẤP THUẬN nếu kết quả có ích (dù chỉ một phần). Chỉ YÊU CẦU TÌM LẠI khi kết quả hoàn toàn không liên quan.

Nếu kết quả đủ tốt, hãy trả về: "APPROVED".
Nếu kết quả hoàn toàn không liên quan (0% liên quan), hãy trả về: "NEEDS_MORE: [Gợi ý từ khóa tìm lại]". 
Lưu ý: Ưu tiên APPROVED nếu có bất kỳ thông tin hữu ích nào.
"""

from server.agents.tools.regulation_tools import (
    calculate_and_submit_scholarship_tool,
    search_bav_events_tool,
    export_transcript_tool
)

# =====================================================
# STATE
# =====================================================
class RegulationState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    sources: list[dict]
    iteration: int
    is_valid: bool


# =====================================================
# TOOLS
# =====================================================
TOOLS = [
    search_regulation, 
    calculate_and_submit_scholarship_tool,
    search_bav_events_tool,
    export_transcript_tool
]


# =====================================================
# NODES
# =====================================================
async def orchestrator_node(state: RegulationState, config: RunnableConfig) -> dict:
    """Node Orchestrator: Lập kế hoạch và tổng hợp câu trả lời."""
    logger.info(f"[Regulation Agent] Orchestrating... iteration {state.get('iteration', 0)}")
    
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

async def critic_node(state: RegulationState) -> dict:
    """Node Critic: Kiểm tra chất lượng kết quả RAG một cách nhẹ nhàng."""
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=settings.OPENAI_API_KEY)
    
    # Chỉ audit nếu vừa gọi search_regulation và chưa lặp quá nhiều
    tool_msgs = [m for m in state["messages"] if isinstance(m, ToolMessage)]
    if not tool_msgs or "search_regulation" not in str(state["messages"][-2]):
        return {"is_valid": True}
    
    # Nếu đã iteration >= 2, tự động approve để tránh loop vô hạn
    if state.get("iteration", 0) >= 2:
        return {"is_valid": True}
        
    audit_prompt = f"{CRITIC_PROMPT}\n\nNội dung RAG:\n{tool_msgs[-1].content[:2000]}"
    audit_resp = await llm.ainvoke([HumanMessage(content=audit_prompt)])
    
    content_upper = audit_resp.content.upper()
    is_valid = "APPROVED" in content_upper or "NEEDS_MORE" not in content_upper
    
    if not is_valid:
        logger.info(f"[Regulation Quality] Tìm lại thông tin: {audit_resp.content[:100]}")
        # Trích xuất gợi ý từ khóa nếu có
        hint = audit_resp.content.replace("NEEDS_MORE:", "").strip()
        feedback = AIMessage(
            content=f"💡 Hệ thống đang tìm thêm thông tin chi tiết hơn về chủ đề này. Gợi ý: {hint[:200]}"
        )
        return {"is_valid": False, "messages": [feedback]}
        
    return {"is_valid": True}


def extract_sources(state: RegulationState) -> dict:
    sources = []
    for msg in state["messages"]:
        if isinstance(msg, ToolMessage) and "📋" in msg.content:
            lines = msg.content.split("\n")
            for line in lines:
                if line.startswith("📋"):
                    sources.append({"title": line.replace("📋", "").strip(), "type": "regulation"})
    return {"sources": sources}


# =====================================================
# ROUTING
# =====================================================
def router(state: RegulationState) -> Literal["tools", "extract_sources"]:
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    # Sau node agent, nếu không có tool calls thì sang extract_sources để END
    return "extract_sources"


# =====================================================
# GRAPH
# =====================================================
def create_regulation_graph():
    workflow = StateGraph(RegulationState)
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
    workflow.add_edge("critic", "agent")
    
    workflow.add_edge("extract_sources", END)
    
    graph = workflow.compile()
    logger.info("[Graph] Regulation Agent Graph (v4.0 Multi-Agent) đã sẵn sàng")
    return graph


_regulation_graph = None
def get_regulation_graph():
    global _regulation_graph
    if _regulation_graph is None:
        _regulation_graph = create_regulation_graph()
    return _regulation_graph


# =====================================================
# MAIN CHAT FUNCTION
# =====================================================
async def chat_with_regulation_agent(query: str, chat_history: list[dict] = None) -> dict:
    messages = []
    if chat_history:
        for msg in chat_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
    messages.append(HumanMessage(content=query))
    
    initial_state: RegulationState = {
        "messages": messages, 
        "sources": [],
        "iteration": 0,
        "is_valid": True
    }
    
    graph = get_regulation_graph()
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

# =====================================================
# STREAMING — Token-by-token streaming qua SSE
# =====================================================
async def stream_regulation_agent(query: str, chat_history: list[dict] = None):
    logger.info(f"[Stream] Nhận câu hỏi: '{query[:100]}'")
    
    messages = []
    if chat_history:
        for msg in chat_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
    
    messages.append(HumanMessage(content=query))
    initial_state: RegulationState = {
        "messages": messages, 
        "sources": [],
        "iteration": 0,
        "is_valid": True
    }
    
    graph = get_regulation_graph()
    tool_calls_log = []
    sources = []
    
    async for event in graph.astream_events(initial_state, version="v2"):
        kind = event["event"]
        
        if kind == "on_chat_model_stream":
            # Chỉ stream token từ orchestrator, bỏ qua critic
            node_name = event.get("metadata", {}).get("langgraph_node", "")
            if node_name == "critic":
                continue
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
            tool_calls_log.append({
                "tool": tool_name,
                "args": {k: str(v)[:100] for k, v in tool_input.items()} if isinstance(tool_input, dict) else {}
            })
            
        elif kind == "on_tool_end":
            tool_name = event.get("name", "unknown")
            output = event["data"].get("output", "")
            output_str = output.content if hasattr(output, "content") else (str(output) if output else "")
            # Inject WIDGET_DATA vào token stream
            if "=====WIDGET_DATA=====" in output_str:
                yield {"type": "token", "content": output_str}
            yield {
                "type": "tool_end",
                "tool": tool_name,
                "output_preview": output_str[:200]
            }

    try:
        result = await graph.ainvoke(initial_state)
        sources = result.get("sources", [])
    except Exception:
        pass

    if sources:
        yield {"type": "sources", "sources": sources}

    yield {"type": "done", "tool_calls": tool_calls_log}
    logger.info(f"[Stream] Hoàn tất | Tools: {len(tool_calls_log)} | Sources: {len(sources)}")
