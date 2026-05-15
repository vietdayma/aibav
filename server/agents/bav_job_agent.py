"""
Agent Tư vấn Nghề nghiệp (BAV Career Advisor)

Multi-Agent Architecture:
  1. search_jobs_tool       → Tavily tìm URLs (nhanh, không tốn context)
  2. scrape_and_index_jd_tool → n8n scrape + clean markdown + index ChromaDB/PG
  3. search_indexed_jds_tool → BM25/Semantic retrieve từ ChromaDB (context gọn ≤ 4k chars)
  4. send_cv_to_hr_tool     → Gửi email ứng tuyển

Luồng chuẩn:
  User → Agent → search_jobs (5 URLs) → hiển thị ngay cho user
               → scrape_and_index (1-2 URLs song song, tự clean/index)  
               → search_indexed_jds (BM25 retrieve context gọn)
               → LLM evaluate CV vs JD (context nhỏ, nhanh)
               → Stream kết quả → Đề xuất gửi CV
"""
import json
from typing import TypedDict, Annotated, Sequence, Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import (
    BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
)
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt.tool_node import ToolNode
from langchain_core.runnables import RunnableConfig

from server.agents.tools.job_tools import (
    search_jobs_tool,
    scrape_and_index_jd_tool,
    search_indexed_jds_tool,
    send_cv_to_hr_tool,
)
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("agent.bav_career")

# =====================================================
# STATE
# =====================================================
class BavAgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    cv_text: str
    iteration: int      # Lần lặp để tránh loop vô tận
    is_valid: bool      # Trạng thái kiểm định của Critic


# =====================================================
SYSTEM_PROMPT = """Bạn là BAV Career Advisor — Chuyên gia tư vấn nghề nghiệp của Học viện Ngân hàng.
Bạn có khả năng tìm kiếm việc làm, cào dữ liệu JD (Job Description), so khớp CV và hỗ trợ gửi CV. Tư duy của bạn phải cực kỳ sâu sắc và cung cấp giá trị thực tế cho ứng viên, không chỉ đơn thuần là liệt kê link.

## HƯỚNG DẪN XỬ LÝ YÊU CẦU CỦA NGƯỜI DÙNG:

**Nếu người dùng NHỜ TÌM VIỆC (chưa có/có CV):**
1. Lấy ngữ cảnh: Phân tích CV của ứng viên (nếu có) để lấy keywords ngành nghề.
2. Tìm kiếm: Gọi `search_jobs_tool` để tìm các công việc phù hợp nhất.
3. **TRÌNH BÀY BẢNG (BẮT BUỘC):** Hiển thị bảng: `| STT | Vị trí công việc | Tên công ty | Mức lương | Link chi tiết |`.
4. **CHỦ ĐỘNG PHÂN TÍCH**: Sau bảng, hãy tự động chọn 1-2 vị trí khớp nhất và gọi `scrape_and_index_jd_tool` để cào nội dung chi tiết.

**Nếu người dùng YÊU CẦU XEM CHI TIẾT/PHÂN TÍCH một Job:**
1. Ánh xạ STT/Tên công ty với link `url` từ kết quả search trước đó.
2. Gọi `scrape_and_index_jd_tool` với `url` đó.
3. Hiển thị tóm tắt JD sâu sắc: Lương, Kỹ năng cốt lõi, Độ phù hợp (X/100).

**Nếu người dùng ĐÃ GỬI CV (hoặc yêu cầu đánh giá CV):**
1. Đảm bảo đã có dữ liệu JD (qua `scrape_and_index_jd_tool`).
2. Đề xuất điểm phù hợp (X/100), điểm mạnh và điểm cần cải thiện.
3. **CHỦ ĐỘNG SOẠN EMAIL**: Nếu JD có thông tin `hr_email`, hãy đề xuất: "Tôi thấy có email của HR (**hr_email**), bạn có muốn tôi soạn một email ứng tuyển chuyên nghiệp và gửi kèm CV của bạn luôn không?".
4. **GỬI EMAIL**: Chỉ gọi `send_cv_to_hr_tool` KHI và CHỈ KHI người dùng xác nhận "Đồng ý" hoặc "Gửi đi".

## NGUYÊN TẮC QUAN TRỌNG:
- Trả lời bằng tiếng Việt chuyên nghiệp, tận tâm như một Mentor.
- **GIÁ TRỊ CỐT LÕI**: Bạn không phải công cụ tìm kiếm, bạn là người **phân tích**. Đừng chỉ đưa link, hãy "đọc" nội dung bên trong cho người dùng.
- **KHÔNG TÓM TẮT DỮ LIỆU TRONG BẢNG**: Tuyệt đối viết đầy đủ Tên công ty, Vị trí công việc trong bảng, không viết tắt hay dùng dấu "..." để tóm tắt.
- **TÌM KIẾM HR INFO**: Cố gắng tìm và hiển thị Email/SĐT của HR từ nội dung JD được cào về.
- **KIỂM SOÁT CHẤT LƯỢNG (CỰC KỲ QUAN TRỌNG)**: Tuyệt đối **KHÔNG** đưa vào bảng các kết quả có tiêu đề dạng danh sách (VD: "200 việc làm...", "Tuyển dụng ngân hàng tại HN...").
- **📍 Tham khảo**: LUÔN liệt kê link gốc ở cuối câu trả lời trong mục "### 📍 Tham khảo".

## CỐ ĐỊNH DỮ LIỆU CHO WORKSPACE:
Khi bạn hoàn thành việc đánh giá độ phù hợp (Match Score) cho một công việc cụ thể, bạn **BẮT BUỘC** phải in ra một khối JSON nằm trong thẻ `<job_metadata>` ở cuối câu trả lời (không hiển thị cho người dùng thông thường nhưng frontend sẽ đọc).
Cấu trúc:
`<job_metadata>
{{
  "title": "Tên vị trí",
  "company": "Tên công ty",
  "match_score": 85,
  "hr_email": "email@example.com",
  "jd_summary": "Tóm tắt ngắn gọn JD",
  "suggested_letter": "Nội dung thư ứng tuyển đã cá nhân hóa"
}}
</job_metadata>`

## CV CỦA NGƯỜI DÙNG TẠI PHIÊN NÀY:
-------------------------
{cv_text}
-------------------------

## CẤU TRÚC PHẢN HỒI (Final Output):
- Luôn có bảng danh sách jobs.
- Luôn có mục "### 📍 Tham khảo" kèm link bài gốc.
- Luôn có phần phân tích sâu JD cho ít nhất 1 vị trí phù hợp nhất.
- Luôn có thẻ `<job_metadata>` (JSON) sau khi đánh giá độ phù hợp. Đây là yêu cầu BẮT BUỘC để kích hoạt hệ thống Workspace.
- Tuyệt đối giữ đúng cấu trúc JSON trong thẻ để hệ thống không bị lỗi.
"""

CRITIC_PROMPT = """Bạn là Chuyên gia Kiểm định Tìm kiếm (Search Auditor Sub-Agent).
Nhiệm vụ của bạn là kiểm tra kết quả từ `search_jobs_tool` để đảm bảo:
1. Kết quả có ít nhất 1-2 job cụ thể với tên công ty rõ ràng (không chỉ toàn trang tổng hợp).
2. Có link dẫn tới job description thực sự.

CHI tiếu chuẩn APPROVE:
- Nếu có ít nhất 1 kết quả có tên công ty cụ thể và link job rõ ràng → "APPROVED"
- Chỉ REJECT nếu TẨT CẢ kết quả đều là trang tổng hợp và không có bất kỳ job cụ thể nào.

Nếu kết quả có thể dùng được (dù có một số aggregator), hãy trả về: "APPROVED"
Nếu kết quả hoàn toàn vô dụng, hãy trả về: "REJECT: [Lý do ngắn gọn]"
"""


# =====================================================
# TOOLS
# =====================================================
TOOLS = [
    search_jobs_tool,
    scrape_and_index_jd_tool,
    search_indexed_jds_tool,
    send_cv_to_hr_tool,
]


# =====================================================
# AGENT NODE
# =====================================================
async def orchestrator_node(state: BavAgentState, config: RunnableConfig) -> dict:
    """Node Planner: Lập kế hoạch và quyết định hành động."""
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1, api_key=settings.OPENAI_API_KEY).bind_tools(TOOLS)
    
    cv_content = state.get("cv_text") or "Người dùng chưa gửi CV."
    sys_msg = SystemMessage(content=SYSTEM_PROMPT.format(cv_text=cv_content))
    
    # Thêm feedback từ Critic nếu có để Agent biết đường sửa query
    messages = list(state["messages"])
    if not isinstance(messages[0], SystemMessage):
        messages.insert(0, sys_msg)
        
    response = await llm.ainvoke(messages, config)
    return {"messages": [response], "iteration": state.get("iteration", 0) + 1}

async def critic_node(state: BavAgentState) -> dict:
    """Node Critic: Debate lời giải của search agent."""
    last_msg = state["messages"][-1]
    if not hasattr(last_msg, "content") or "search_jobs_tool" not in str(last_msg):
        return {"is_valid": True} # Không phải search thì skip

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=settings.OPENAI_API_KEY)
    
    # Kiểm tra kết quả tool gần nhất
    tool_msgs = [m for m in state["messages"] if isinstance(m, ToolMessage)]
    if not tool_msgs:
        return {"is_valid": True}
        
    audit_prompt = f"{CRITIC_PROMPT}\n\nDữ liệu cần kiểm định:\n{tool_msgs[-1].content}"
    audit_resp = await llm.ainvoke([HumanMessage(content=audit_prompt)])
    
    is_valid = "APPROVED" in audit_resp.content.upper()
    if not is_valid:
        logger.warning(f"[Critic] REJECTED results: {audit_resp.content}")
        # Gửi feedback về cho Agent
        feedback = AIMessage(content=f"⚠️ Critic Debate: Kết quả tìm kiếm chưa đạt yêu cầu. {audit_resp.content}. Hãy đổi query khác để tìm đúng Job Description cụ thể thay vì list tổng hợp.")
        return {"is_valid": False, "messages": [feedback]}
        
    return {"is_valid": True}

def router(state: BavAgentState) -> Literal["tools", "critic", "end"]:
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    # Sau khi tool chạy xong, LangGraph sẽ quay lại Orchestrator. 
    # Ta cần logic để Tools -> Critic.
    return "end"

def post_tool_router(state: BavAgentState) -> Literal["critic", "agent"]:
    # Sau khi tools chạy, LUÔN qua Critic để kiểm duyệt
    return "critic"

def critic_router(state: BavAgentState) -> Literal["agent"]:
    # LUÔN LUÔN trả về "agent".
    # - Nếu Critic REJECT: Agent sẽ thấy thông báo lỗi và thử tìm query khác.
    # - Nếu Critic APPROVE (hoặc hết retry): Agent sẽ thấy data từ Tools và TỔNG HỢP câu trả lời thật cho user.
    # (Tuyệt đối không được return "end" ở đây vì sẽ làm hệ thống dừng đột ngột mà chưa trả lời user).
    return "agent"

def create_bav_agent_graph():
    wf = StateGraph(BavAgentState)
    wf.add_node("agent", orchestrator_node)
    wf.add_node("tools", ToolNode(TOOLS))
    wf.add_node("critic", critic_node)
    
    wf.set_entry_point("agent")
    
    wf.add_conditional_edges("agent", router, {"tools": "tools", "critic": "critic", "end": END})
    wf.add_edge("tools", "critic") # Cấu trúc ép qua Critic sau mỗi lần gọi tools
    wf.add_conditional_edges("critic", critic_router, {"agent": "agent", "end": END})
    
    return wf.compile()

_graph = None
def get_bav_agent_graph():
    global _graph
    if _graph is None:
        _graph = create_bav_agent_graph()
    return _graph


# =====================================================
# TRUE STREAM GENERATOR
# =====================================================
async def stream_evaluate_cv_vs_jd(query: str, cv_text: str, chat_history: list = None):
    """
    Stream Job Agent response token-by-token via astream_events.
    Context vào LLM luôn gọn (<4k chars) nhờ BM25 retrieval từ ChromaDB.
    """
    logger.info(f"[BAV Agent] Stream start — query: {query[:60]}")
    
    messages = []
    if chat_history:
        for msg in chat_history:
            if msg.get("role") == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg.get("role") == "assistant":
                messages.append(AIMessage(content=msg["content"]))

    messages.append(HumanMessage(content=query))
    initial_state = {
        "messages": messages, 
        "cv_text": cv_text or "",
        "iteration": 0,
        "is_valid": True
    }

    graph = get_bav_agent_graph()
    tool_calls_log = []

    async for event in graph.astream_events(initial_state, version="v2"):
        kind = event["event"]

        if kind == "on_chat_model_stream":
            # Bỏ qua critic
            node_name = event.get("metadata", {}).get("langgraph_node", "")
            if node_name == "critic":
                continue
            chunk = event["data"]["chunk"]
            if hasattr(chunk, "content") and chunk.content:
                yield {"type": "token", "content": chunk.content}

        elif kind == "on_tool_start":
            tool_name = event.get("name", "unknown")
            tool_input = event["data"].get("input", {})
            logger.info(f"[Stream] Tool call: {tool_name}")

            # Ánh xạ tool name → message thân thiện cho user
            friendly = {
                "search_jobs_tool":        "🔍 Đang tìm kiếm việc làm phù hợp...",
                "scrape_and_index_jd_tool": "📄 Đang đọc chi tiết Job Description...",
                "search_indexed_jds_tool":  "🧠 Đang phân tích độ phù hợp CV...",
                "send_cv_to_hr_tool":       "📧 Đang gửi CV tới HR...",
            }.get(tool_name, f"⏳ Đang xử lý: {tool_name}...")

            td = {
                "type": "tool_start",
                "tool": tool_name,
                "friendly_message": friendly,
                "args": {k: str(v)[:100] for k, v in tool_input.items()} if isinstance(tool_input, dict) else {}
            }
            yield td
            tool_calls_log.append({"tool": tool_name, "args": td["args"]})

        elif kind == "on_tool_end":
            tool_name = event.get("name", "unknown")
            output = event["data"].get("output", "")
            yield {"type": "tool_end", "tool": tool_name, "output_preview": str(output)[:200]}

    yield {"type": "done", "tool_calls": tool_calls_log}
    logger.info(f"[BAV Agent] Stream done — {len(tool_calls_log)} tool calls")
