import json
from typing import TypedDict, Annotated, Sequence, Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt.tool_node import ToolNode
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from server.core.config import settings
from server.core.logging_config import setup_logger
from server.services.embedding_engine import advanced_rag_search, format_rag_context

logger = setup_logger("agent.bav_scholarship")

# =====================================================
# TOOLS
# =====================================================
@tool
def search_internal_scholarships(query: str) -> str:
    """
    Tìm kiếm thông tin học bổng trong nội bộ trường đại học (từ CSDL ChromaDB).
    Kết quả trả về sẽ có chứa thông tin chi tiết về học bổng và image_url (nếu có).
    Chỉ dùng tool này khi user chỉ định học bổng của trường hoặc không chỉ định bên trong/ngoài.
    """
    logger.info(f"[Tool] search_internal_scholarships | query='{query}'")
    results = advanced_rag_search(
        settings.COLLECTION_SCHOLARSHIPS, 
        query, 
        n_results=3, 
        candidate_pool=10,
        where={"doc_type": "scholarship"}
    )
    if not results:
        return "Không tìm thấy học bổng nội bộ nào phù hợp với yêu cầu."
    
    # We construct a rich context string including image URLs for the LLM
    parts = []
    for i, r in enumerate(results):
        doc = r.get("document", "")
        meta = r.get("metadata", {})
        title = meta.get("title", f"Học bổng #{i+1}")
        image_url = meta.get("image_url", "Không có hình ảnh")
        parts.append(f"[{i+1}] {title}\nNội dung: {doc}\nImage URL: {image_url}")
        
    return "\n\n".join(parts)

@tool
def search_external_scholarships(query: str) -> str:
    """
    Tìm kiếm thông tin học bổng bên ngoài trường (Quốc tế, Chính phủ, Tổ chức phi chính phủ) bằng cách tìm kiếm trên Internet qua Tavily.
    Chỉ dùng khi sinh viên hỏi về học bổng du học hoặc các quỹ bên ngoài trường.
    """
    logger.info(f"[Tool] search_external_scholarships | query='{query}'")
    try:
        from langchain_community.tools.tavily_search import TavilySearchResults
        tavily = TavilySearchResults(api_key=settings.TAVILY_API_KEY, max_results=3)
        res = tavily.invoke(query)
        if isinstance(res, list):
            out = []
            for r in res:
                out.append(f"URL: {r.get('url')}\nContent: {r.get('content')}")
            return "\n\n".join(out)
        return str(res)
    except Exception as e:
        logger.error(f"External search error: {e}")
        return "Hiện tại không kết nối được dịch vụ tìm kiếm ngoài trường."

@tool
def provide_scholarship_application_form(scholarship_name: str) -> str:
    """
    Cung cấp Form Đăng ký Học Bổng (Application Form) cho sinh viên điền ngay trên giao diện chat.
    Gọi tool này CHỈ KHI sinh viên chốt muốn ĐĂNG KÝ hoặc nộp hồ sơ xin học bổng.
    Đầu vào (scholarship_name) là tên của học bổng sinh viên muốn xin.
    Tool này sẽ kích hoạt Frontend hiển thị Form, vì vậy LLM cần bọc chuỗi trả về này vào kết quả.
    """
    logger.info(f"[Tool] provide_scholarship_application_form | name='{scholarship_name}'")
    
    # Ký hiệu đặc biệt để Frontend (React) nhận diện và Build rẽ nhánh hiển thị Widget
    form_json = {
        "type": "widget_form",
        "action": "scholarship_apply",
        "scholarship_name": scholarship_name,
        "fields": ["Họ và tên", "Mã sinh viên", "Email sinh viên", "Số điện thoại", "GPA (Hệ 4)", "Lý do ứng tuyển"],
        "submit_api": "/api/v1/agents/scholarship/apply"
    }
    
    return f"=====WIDGET_DATA=====\n{json.dumps(form_json, ensure_ascii=False)}\n==================\n(Hệ thống đang hiển thị form đăng ký...)"


SCHOLARSHIP_TOOLS = [search_internal_scholarships, search_external_scholarships, provide_scholarship_application_form]

# =====================================================
# STATE
# =====================================================
class ScholarshipState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    iteration: int

# =====================================================
# PROMPT
# =====================================================
SCHOLARSHIP_PROMPT = """Bạn là Scholarship Agent — Trợ lý Tư vấn Học bổng chuyên nghiệp.
Nhiệm vụ của bạn là hỗ trợ sinh viên tìn kiếm, giải đáp thắc mắc và hướng dẫn đăng ký các quỹ học bổng trong và ngoài nhà trường.

HƯỚNG DẪN CÁC BƯỚC:
1. LUÔN Bắt đầu bằng việc xác định loại học bổng sinh viên cần (Nội bộ trường hay bên ngoài).
2. Gọi công cụ `search_internal_scholarships` hoặc `search_external_scholarships` tương ứng.
3. Khi trình bày thông tin học bổng (đặc biệt là nội bộ), NẾU kết quả tìm kiếm có bao gồm `Image URL: <link>`, bạn BẮT BUỘC phải nhúng hình ảnh đó vào nội dung chat bằng cú pháp Markdown: `![<Mô tả ngắn>](<Image URL>)`. Đặt hình ảnh trên cùng của đoạn thông tin học bổng đó cho đẹp mắt.
4. Về việc Đăng ký/Apply Học bổng:
   - Mục đích của Hệ thống Multi-Agent là thu thập "Hồ sơ Sơ bộ (Pre-screening)" của sinh viên để đánh giá mức độ phù hợp và thống kê.
   - NẾU sinh viên có ý định "Muốn đăng ký", "Xin nộp hồ sơ", hãy GỌI công cụ `provide_scholarship_application_form` với tên học bổng đó. In ra chuỗi trả về của công cụ đó y nguyên để hệ thống giao diện bật lên Form.
   - TRONG LÚC ĐÓ, hãy giải thích rõ: "Đây là mẫu Đăng ký sơ bộ trên hệ thống của BAV để Nhà trường/Hệ thống AI hỗ trợ lưu trữ và tư vấn hồ sơ. Đối với các quỹ bên ngoài (như Học bổng chính phủ, học bổng Mỹ/Nhật...), bạn vẫn sẽ cần hoàn thiện thủ tục trên trang web chính thức của họ sau khi điền form sơ bộ này."
5. Cổ vũ sinh viên, giữ thái độ chuyên nghiệp, thân thiện.

ĐỊNH DẠNG:
- Dùng tiếng Việt hoàn hảo.
- Trình bày thông tin Yêu cầu, Mức học bổng, Deadline bằng gạch đầu dòng rõ ràng.
"""

# =====================================================
# NODES AND GRAPH
# =====================================================
async def agent_node(state: ScholarshipState, config: RunnableConfig) -> dict:
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1, api_key=settings.OPENAI_API_KEY).bind_tools(SCHOLARSHIP_TOOLS)
    messages = list(state["messages"])
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages.insert(0, SystemMessage(content=SCHOLARSHIP_PROMPT))
    response = await llm.ainvoke(messages, config)
    return {"messages": [response], "iteration": state.get("iteration", 0) + 1}

def router(state: ScholarshipState) -> Literal["tools", "end"]:
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return "end"

def create_scholarship_graph():
    wf = StateGraph(ScholarshipState)
    wf.add_node("agent", agent_node)
    wf.add_node("tools", ToolNode(SCHOLARSHIP_TOOLS))
    
    wf.set_entry_point("agent")
    wf.add_conditional_edges("agent", router, {"tools": "tools", "end": END})
    wf.add_edge("tools", "agent")
    
    return wf.compile()

_graph = None
def get_scholarship_graph():
    global _graph
    if _graph is None:
        _graph = create_scholarship_graph()
    return _graph

# =====================================================
# STREAM GENERATOR
# =====================================================
async def stream_scholarship_agent(query: str, chat_history: list = None):
    logger.info(f"[Scholarship Agent] Stream start — query: {query[:60]}")
    messages = []
    if chat_history:
        for msg in chat_history:
            role = msg.get("role", "user")
            if role == "user": messages.append(HumanMessage(content=msg["content"]))
            elif role == "assistant": messages.append(AIMessage(content=msg["content"]))
    
    messages.append(HumanMessage(content=query))
    initial_state = {"messages": messages, "iteration": 0}
    graph = get_scholarship_graph()
    
    async for event in graph.astream_events(initial_state, version="v2"):
        kind = event["event"]
        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            if hasattr(chunk, "content") and chunk.content:
                yield {"type": "token", "content": chunk.content}
        elif kind == "on_tool_start":
            yield {"type": "tool_start", "tool": event["name"], "args": event["data"].get("input", {})}
        elif kind == "on_tool_end":
            raw_output = event["data"].get("output", "")
            tool_output = raw_output.content if hasattr(raw_output, "content") else str(raw_output)
            if "=====WIDGET_DATA=====" in tool_output:
                yield {"type": "token", "content": tool_output}
            yield {"type": "tool_end", "tool": event["name"], "output": tool_output[:200]}
    
    yield {"type": "done"}
