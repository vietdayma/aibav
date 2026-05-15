import json
from datetime import datetime
from typing import TypedDict, Annotated, Sequence, Literal

from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt.tool_node import ToolNode
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from server.core.config import settings
from server.core.logging_config import setup_logger
from server.services.embedding_engine import advanced_rag_search
from server.agents.tools.web_search import search_web

logger = setup_logger("agent.bav_event")

# =====================================================
# TOOLS
# =====================================================

@tool
def search_events(query: str) -> str:
    """
    Tìm kiếm sự kiện, hội thảo, cuộc thi tại Học viện Ngân hàng từ cơ sở dữ liệu nội bộ.
    Dùng tool này để tra cứu thông tin: tên sự kiện, thời gian, địa điểm, mô tả, điểm rèn luyện.
    """
    logger.info(f"[Tool] search_events | query='{query}'")
    # Thử không filter trước, nếu rống mới filter
    results = advanced_rag_search(
        settings.COLLECTION_EVENTS,
        query,
        n_results=5,
        candidate_pool=15,
    )
    # Fallback: filter theo doc_type nếu có kết quả
    if not results:
        results = advanced_rag_search(
            settings.COLLECTION_EVENTS,
            query,
            n_results=5,
            candidate_pool=15,
            where={"doc_type": "event"}
        )
    if not results:
        return (
            "Hiện tại hệ thống chưa có dữ liệu sự kiện nào được cập nhật.\n"
            "Bạn có thể tra cứu trực tiếp tại website chính thức của Học viện Ngân hàng: https://hvnh.edu.vn"
        )

    parts = []
    for i, r in enumerate(results):
        doc = r.get("document", "")
        meta = r.get("metadata", {})
        title = meta.get("title", f"Sự kiện #{i+1}")
        event_date = meta.get("event_date", "Chưa xác định")
        location = meta.get("location", "Chưa xác định")
        rl_points = meta.get("rl_points", "0")
        event_type = meta.get("event_type", "Hội thảo")
        image_url = meta.get("image_url", "")
        event_id = meta.get("event_id", f"evt_{i+1}")
        registration_url = meta.get("registration_url", "")
        ticket_price = meta.get("ticket_price", "Miễn phí")
        deadline = meta.get("registration_deadline", "")
        is_external = meta.get("is_external", "False").lower() == "true"
        badge = "🌐 Sự kiện bên ngoài HVNH" if is_external else "🏛️ Sự kiện nội bộ HVNH"

        part = (
            f"[{i+1}] **{title}** (ID: {event_id})\n"
            f"🏷️ {badge} | Loại: {event_type}\n"
            f"📅 Ngày: {event_date}"
            + (f" | ⏰ Hạn ĐK: {deadline}" if deadline else "") + "\n"
            f"📍 {location}\n"
            f"💰 Học phí: {ticket_price}"
            + (f" | ⭐ Điểm rèn luyện: {rl_points} điểm" if rl_points and rl_points != "0" else "") + "\n"
            f"🔗 Đăng ký: {registration_url if registration_url else 'Liên hệ ban tổ chức'}\n"
            f"📝 {doc[:300]}..."
        )
        if image_url:
            part += f"\n![{title}]({image_url})"
        parts.append(part)

    return "\n\n---\n\n".join(parts)


@tool
def get_event_detail(event_id: str) -> str:
    """
    Lấy thông tin chi tiết đầy đủ của một sự kiện cụ thể theo ID.
    Dùng khi sinh viên muốn biết thêm chi tiết về một sự kiện cụ thể.
    """
    logger.info(f"[Tool] get_event_detail | event_id='{event_id}'")
    results = advanced_rag_search(
        settings.COLLECTION_EVENTS,
        event_id,
        n_results=1,
        candidate_pool=5,
    )
    if not results:
        return f"Không tìm thấy sự kiện với ID '{event_id}'."

    r = results[0]
    doc = r.get("document", "")
    meta = r.get("metadata", {})
    return (
        f"**{meta.get('title', 'Sự kiện')}**\n"
        f"- Ngày: {meta.get('event_date', 'N/A')}\n"
        f"- Địa điểm: {meta.get('location', 'N/A')}\n"
        f"- Loại hình: {meta.get('event_type', 'N/A')}\n"
        f"- Điểm rèn luyện: {meta.get('rl_points', 0)} điểm\n"
        f"- Đơn vị tổ chức: {meta.get('organizer', 'HVNH')}\n"
        f"- Hạn đăng ký: {meta.get('registration_deadline', 'N/A')}\n\n"
        f"{doc}"
    )


@tool
def register_for_event(event_id: str, event_name: str) -> str:
    """
    Tạo Form Đăng ký tham gia sự kiện ngay trong giao diện chat.
    Gọi tool này KHI và CHỈ KHI sinh viên bày tỏ ý muốn đăng ký hoặc tham gia một sự kiện cụ thể.
    Tham số event_id và event_name lấy từ kết quả search_events trước đó.
    """
    logger.info(f"[Tool] register_for_event | event_id='{event_id}', name='{event_name}'")

    # Tra cứu metadata để lấy registration_url, is_external, ticket_price
    results = advanced_rag_search(settings.COLLECTION_EVENTS, event_id, n_results=1, candidate_pool=5, where={"doc_type": "event"})
    meta = results[0].get("metadata", {}) if results else {}

    registration_url = meta.get("registration_url", "")
    is_external = meta.get("is_external", "False").lower() == "true"
    ticket_price = meta.get("ticket_price", "Miễn phí")
    event_date = meta.get("event_date", "")
    location = meta.get("location", "")
    rl_points = meta.get("rl_points", "0")
    event_type = meta.get("event_type", "Sự kiện")
    registration_deadline = meta.get("registration_deadline", "")
    image_url = meta.get("image_url", "")

    form_json = {
        "type": "widget_form",
        "action": "event_register",
        "event_id": event_id,
        "event_name": event_name,
        "event_type": event_type,
        "event_date": event_date,
        "location": location,
        "ticket_price": ticket_price,
        "rl_points": rl_points,
        "registration_deadline": registration_deadline,
        "image_url": image_url,
        "is_external": is_external,
        "registration_url": registration_url,
        "fields": [
            "Họ và tên",
            "Mã sinh viên (VD: 21A12345)",
            "Số điện thoại",
            "Email sinh viên",
            "Lớp / Khóa học"
        ],
        "submit_api": "/api/v1/agents/event/register"
    }

    return (
        f"=====WIDGET_DATA=====\n"
        f"{json.dumps(form_json, ensure_ascii=False)}\n"
        f"==================\n"
        f"(Hệ thống đang hiển thị form đăng ký sự kiện...)"
    )


@tool
def set_event_reminder(event_id: str, event_name: str, event_date: str, days_before: int = 1) -> str:
    """
    Đặt nhắc nhở cho một sự kiện. Sinh viên sẽ nhận thông báo trước sự kiện theo số ngày chỉ định.
    Dùng khi sinh viên yêu cầu: 'nhắc tôi', 'nhắc nhở', 'báo trước X ngày'.
    Tham số days_before mặc định là 1 ngày trước sự kiện.
    """
    logger.info(f"[Tool] set_event_reminder | event_id='{event_id}', days_before={days_before}")

    reminder_json = {
        "type": "widget_reminder",
        "action": "event_reminder",
        "event_id": event_id,
        "event_name": event_name,
        "event_date": event_date,
        "days_before": days_before,
        "submit_api": "/api/v1/agents/event/set-reminder"
    }

    return (
        f"=====WIDGET_DATA=====\n"
        f"{json.dumps(reminder_json, ensure_ascii=False)}\n"
        f"==================\n"
        f"(Hệ thống đang hiển thị widget đặt nhắc nhở...)"
    )


EVENT_TOOLS = [search_events, get_event_detail, register_for_event, set_event_reminder, search_web]


# =====================================================
# STATE & PROMPT
# =====================================================

class EventState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    iteration: int


CURRENT_DATE = datetime.now().strftime("%d/%m/%Y")

EVENT_PROMPT = f"""Bạn là Event Agent — Trợ lý Thông tin Sự kiện chuyên nghiệp của Học viện Ngân hàng (HVNH).
Ngày hôm nay: {CURRENT_DATE}

NHIỆM VỤ:
Hỗ trợ sinh viên tra cứu, tìm hiểu và đăng ký tham gia các sự kiện, hội thảo, cuộc thi học thuật và hoạt động ngoại khóa tại HVNH.

HƯỚNG DẪN (Tuân thủ nghiêm):
1. Khi sinh viên hỏi về sự kiện → GỌI `search_events` để tìm kiếm từ CSDL nội bộ trước.
2. NẾU KHÔNG CÓ TRONG CSDL (sự kiện bên ngoài HVNH, workshop, công nghệ, kinh tế ngoài trường) → GỌI tool `search_web` để tra cứu internet.
3. Khi trình bày sự kiện có `Image URL` → BẮT BUỘC nhúng hình ảnh bằng Markdown: `![Tên sự kiện](URL)`.
4. Trình bày thông tin sự kiện rõ ràng: tên, ngày, địa điểm, điểm rèn luyện, mô tả.
5. Khi sinh viên muốn ĐĂNG KÝ tham gia → GỌI `register_for_event`. In chuỗi trả về y nguyên.
6. Khi sinh viên muốn ĐẶT NHẮC NHỞ → GỌI `set_event_reminder`. In chuỗi trả về y nguyên.
7. Chủ động GỢI Ý đăng ký nếu sự kiện có điểm rèn luyện cao hoặc gần ngày học.
8. Luôn khuyến khích sinh viên tham gia các hoạt động phong trào để tích lũy điểm rèn luyện.

ĐỊNH DẠNG PHẢN HỒI:
- Dùng tiếng Việt chuẩn, thân thiện và cổ vũ.
- Trình bày thông tin bằng bảng hoặc gạch đầu dòng rõ ràng.
- Sau khi trình bày xong sự kiện, LUÔN hỏi: "Bạn có muốn đăng ký tham gia không?" hoặc "Bạn có muốn được nhắc nhở trước sự kiện này không?"
"""


# =====================================================
# NODES AND GRAPH
# =====================================================

async def agent_node(state: EventState, config: RunnableConfig) -> dict:
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.1,
        api_key=settings.OPENAI_API_KEY
    ).bind_tools(EVENT_TOOLS)

    messages = list(state["messages"])
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages.insert(0, SystemMessage(content=EVENT_PROMPT))

    response = await llm.ainvoke(messages, config)
    return {"messages": [response], "iteration": state.get("iteration", 0) + 1}


def router(state: EventState) -> Literal["tools", "end"]:
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return "end"


def create_event_graph():
    wf = StateGraph(EventState)
    wf.add_node("agent", agent_node)
    wf.add_node("tools", ToolNode(EVENT_TOOLS))

    wf.set_entry_point("agent")
    wf.add_conditional_edges("agent", router, {"tools": "tools", "end": END})
    wf.add_edge("tools", "agent")

    return wf.compile()


_graph = None


def get_event_graph():
    global _graph
    if _graph is None:
        _graph = create_event_graph()
    return _graph


# =====================================================
# STREAM GENERATOR
# =====================================================

async def stream_event_agent(query: str, chat_history: list = None):
    logger.info(f"[Event Agent] Stream start — query: {query[:60]}")
    messages = []
    if chat_history:
        for msg in chat_history:
            role = msg.get("role", "user")
            if role == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif role == "assistant":
                messages.append(AIMessage(content=msg["content"]))

    messages.append(HumanMessage(content=query))
    initial_state = {"messages": messages, "iteration": 0}
    graph = get_event_graph()

    total_tokens = 0
    async for event in graph.astream_events(initial_state, version="v2"):
        kind = event["event"]
        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            # Bắt metadata về tokens (thường ở chunk cuối)
            if hasattr(chunk, "usage_metadata") and chunk.usage_metadata:
                total_tokens += chunk.usage_metadata.get("total_tokens", 0)
            
            if hasattr(chunk, "content") and chunk.content:
                yield {"type": "token", "content": chunk.content}
        elif kind == "on_tool_start":
            yield {"type": "tool_start", "tool": event["name"], "args": event["data"].get("input", {})}
        elif kind == "on_tool_end":
            raw_output = event["data"].get("output", "")
            tool_output = raw_output.content if hasattr(raw_output, "content") else str(raw_output)
            # Inject WIDGET_DATA vào token stream để frontend render form
            if "=====WIDGET_DATA=====" in tool_output:
                yield {"type": "token", "content": tool_output}
                yield {"type": "tool_end", "tool": event["name"], "output": "WIDGET_DATA injected"}
            else:
                yield {"type": "tool_end", "tool": event["name"], "output": tool_output[:500]}

    if total_tokens > 0:
        yield {"type": "usage", "total_tokens": total_tokens}
    yield {"type": "done"}

